"""App service — Phase 3a: app CRUD, search, slug generation, categories.

(Rating recalculation lands in Phase 3b alongside reviews.)
"""
import logging
import math
import os

from fastapi import HTTPException, status
from sqlalchemy import case, func, or_
from sqlalchemy.orm import Query, Session

from app.models import App, AppVersion, Category, Download, User
from app.schemas import AppCreate, AppUpdate
from app.schemas.app import AppListItem, PaginatedApps
from app.schemas.category import CategoryWithCount
from app.services import file_service
from app.utils.slug import slugify

_log = logging.getLogger(__name__)


def _not_found(code: str, msg: str) -> HTTPException:
    """Build a 404 HTTPException with a structured detail dict."""
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"detail": msg, "code": code},
    )


def _validate_category(db: Session, category_id: int | None) -> None:
    """Assert that category_id exists in the database (no-op when None).

    Raises:
        HTTPException 404 CATEGORY_NOT_FOUND if the category does not exist.
    """
    if category_id is not None and db.get(Category, category_id) is None:
        raise _not_found("CATEGORY_NOT_FOUND", f"Category {category_id} does not exist")


def generate_unique_slug(db: Session, name: str) -> str:
    """Slugify name and append a numeric suffix until the slug is unique."""
    base = slugify(name)
    candidate = base
    i = 2
    while db.query(App).filter(App.slug == candidate).first() is not None:
        candidate = f"{base}-{i}"
        i += 1
    return candidate


def create_app(db: Session, data: AppCreate, creator_id: int) -> App:
    """Create a new App record with a unique slug and persist it.

    Raises:
        HTTPException 404 CATEGORY_NOT_FOUND if data.category_id is invalid.
    """
    _validate_category(db, data.category_id)
    app = App(
        **data.model_dump(),
        slug=generate_unique_slug(db, data.name),
        created_by=creator_id,
    )
    db.add(app)
    db.commit()
    db.refresh(app)
    return app


def _get_or_404(db: Session, slug: str) -> App:
    """Fetch an App by slug or raise 404 APP_NOT_FOUND."""
    app = db.query(App).filter(App.slug == slug).first()
    if app is None:
        raise _not_found("APP_NOT_FOUND", f"No app with slug '{slug}'")
    return app


def _can_see_drafts(viewer: User | None) -> bool:
    """Return True only if the viewer is a logged-in admin."""
    return viewer is not None and viewer.is_admin


def get_app(db: Session, slug: str, viewer: User | None) -> App:
    """Return a published app by slug; admins may also retrieve drafts.

    Raises:
        HTTPException 404 APP_NOT_FOUND if the slug is unknown or the app is
            a draft and the viewer is not an admin.
    """
    app = _get_or_404(db, slug)
    if not app.is_published and not _can_see_drafts(viewer):
        raise _not_found("APP_NOT_FOUND", f"No app with slug '{slug}'")
    return app


_SORTS = {
    "newest": lambda: App.created_at.desc(),
    "name": lambda: App.name.asc(),
    "top_rated": lambda: App.average_rating.desc(),
    "most_downloaded": lambda: App.download_count.desc(),
}


def _visible_query(db: Session, include_unpublished: bool, viewer: User | None):
    """Return a base query scoped to apps the viewer is permitted to see."""
    q = db.query(App)
    if not (include_unpublished and _can_see_drafts(viewer)):
        q = q.filter(App.is_published.is_(True))
    return q


def _paginate(q: Query, page: int, limit: int) -> PaginatedApps:
    """Slice a SQLAlchemy query into a PaginatedApps response."""
    total = q.count()
    pages = math.ceil(total / limit) if total else 0
    rows = q.offset((page - 1) * limit).limit(limit).all()
    return PaginatedApps(
        items=[AppListItem.model_validate(r) for r in rows],
        total=total,
        page=page,
        limit=limit,
        pages=pages,
    )


def list_apps(
    db: Session,
    *,
    page: int,
    limit: int,
    category: str | None,
    sort: str,
    featured: bool | None,
    include_unpublished: bool,
    viewer: User | None,
) -> PaginatedApps:
    """Return a paginated, filtered, sorted list of apps.

    Applies category, featured, and visibility filters before sorting and
    delegating to _paginate.
    """
    q = _visible_query(db, include_unpublished, viewer)
    if category is not None:
        q = q.join(Category, App.category_id == Category.id).filter(Category.slug == category)
    if featured is not None:
        q = q.filter(App.is_featured.is_(featured))
    order = _SORTS.get(sort, _SORTS["newest"])()
    q = q.order_by(order)
    return _paginate(q, page, limit)


def search_apps(
    db: Session,
    q: str,
    *,
    page: int,
    limit: int,
    viewer: User | None,
) -> PaginatedApps:
    """Search published apps by name, tagline, and description with ranked results.

    Name matches rank first, tagline second, description third.
    Returns an empty page immediately for a blank query.
    """
    term = (q or "").strip()
    if not term:
        return PaginatedApps(items=[], total=0, page=page, limit=limit, pages=0)
    like = f"%{term}%"
    query = _visible_query(db, include_unpublished=False, viewer=viewer).filter(
        or_(
            App.name.ilike(like),
            App.tagline.ilike(like),
            App.description.ilike(like),
        )
    )
    rank = case(
        (App.name.ilike(like), 0),
        (App.tagline.ilike(like), 1),
        else_=2,
    )
    query = query.order_by(rank, App.created_at.desc())
    return _paginate(query, page, limit)


def update_app(db: Session, slug: str, data: AppUpdate) -> App:
    """Apply a partial update (only set fields) to an existing app.

    Raises:
        HTTPException 404 APP_NOT_FOUND if the slug is unknown.
        HTTPException 404 CATEGORY_NOT_FOUND if the new category_id is invalid.
    """
    app = _get_or_404(db, slug)
    patch = data.model_dump(exclude_unset=True)
    if "category_id" in patch:
        _validate_category(db, patch["category_id"])
    for field, value in patch.items():
        setattr(app, field, value)
    db.commit()
    db.refresh(app)
    return app


def delete_app(db: Session, slug: str) -> None:
    """Delete an app and best-effort remove its associated uploaded files.

    Raises:
        HTTPException 404 APP_NOT_FOUND if the slug is unknown.
    """
    app = _get_or_404(db, slug)
    file_urls = [app.icon_url]
    file_urls += [v.file_path for v in app.versions]
    file_urls += [s.file_path for s in app.screenshots]
    db.delete(app)
    db.commit()
    for url in file_urls:
        try:
            file_service.delete_file(url)
        except Exception as exc:  # best-effort: a locked/undeletable file must not orphan the rest
            _log.warning("Could not delete file %s after deleting app '%s': %s", url, slug, exc)


def list_categories(db: Session) -> list[CategoryWithCount]:
    """Return all categories ordered by name, each annotated with its published app count."""
    rows = (
        db.query(Category, func.count(App.id))
        .outerjoin(App, (App.category_id == Category.id) & (App.is_published.is_(True)))
        .group_by(Category.id)
        .order_by(Category.name.asc())
        .all()
    )
    return [
        CategoryWithCount(
            id=c.id, name=c.name, slug=c.slug, icon=c.icon,
            description=c.description, app_count=count,
        )
        for c, count in rows
    ]


def get_app_any(db: Session, slug: str) -> App:
    """Fetch an app by slug regardless of publish state (for admin sub-resource ops).

    Raises:
        HTTPException 404 APP_NOT_FOUND if the slug is unknown.
    """
    return _get_or_404(db, slug)


def _friendly_filename(file_path: str) -> str:
    """Recover a human download name from a stored `{uuid}_{original}` filename."""
    base = os.path.basename(file_path)
    return base.split("_", 1)[1] if "_" in base else base


def register_download(
    db: Session,
    slug: str,
    version_id: int | None,
    user: User | None,
    ip: str | None,
    ua: str | None,
) -> tuple[str, str]:
    """Log a download, bump app + version counters, and return (disk_path, filename).

    Resolves the requested version (or the latest version with a release file),
    inserts a Download row, increments both counters, and returns the on-disk path
    plus a friendly download filename.

    Raises:
        HTTPException 404 APP_NOT_FOUND (unknown/draft hidden from viewer),
            404 NO_RELEASE_AVAILABLE (no downloadable release / missing file).
    """
    app = get_app(db, slug, user)
    if version_id is not None:
        version = db.get(AppVersion, version_id)
        if version is None or version.app_id != app.id or not version.file_path:
            raise _not_found("NO_RELEASE_AVAILABLE", f"No downloadable release for version {version_id}")
    else:
        version = (
            db.query(AppVersion)
            .filter(AppVersion.app_id == app.id, AppVersion.file_path.isnot(None))
            .order_by(AppVersion.created_at.desc(), AppVersion.id.desc())
            .first()
        )
        if version is None:
            raise _not_found("NO_RELEASE_AVAILABLE", f"App '{slug}' has no downloadable release")
    disk_path = file_service.resolve_path(version.file_path)
    if disk_path is None or not os.path.isfile(disk_path):
        raise _not_found("NO_RELEASE_AVAILABLE", "Release file is missing on disk")
    db.add(Download(
        app_id=app.id,
        version_id=version.id,
        user_id=user.id if user else None,
        ip_address=ip,
        user_agent=ua,
    ))
    app.download_count = (app.download_count or 0) + 1
    version.download_count = (version.download_count or 0) + 1
    db.commit()
    return disk_path, _friendly_filename(version.file_path)
