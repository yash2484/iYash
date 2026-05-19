"""App service — Phase 3: CRUD, search, slug generation, rating recalculation."""
import logging
import math

from fastapi import HTTPException, status
from sqlalchemy import case, func, or_
from sqlalchemy.orm import Session

from app.models import App, Category, User
from app.schemas import AppCreate, AppUpdate
from app.schemas.app import AppListItem, PaginatedApps
from app.schemas.category import CategoryWithCount
from app.services import file_service
from app.utils.slug import slugify

_log = logging.getLogger(__name__)


def _not_found(code: str, msg: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"detail": msg, "code": code},
    )


def _validate_category(db: Session, category_id: int | None) -> None:
    if category_id is not None and db.get(Category, category_id) is None:
        raise _not_found("CATEGORY_NOT_FOUND", f"Category {category_id} does not exist")


def generate_unique_slug(db: Session, name: str) -> str:
    base = slugify(name)
    candidate = base
    i = 2
    while db.query(App).filter(App.slug == candidate).first() is not None:
        candidate = f"{base}-{i}"
        i += 1
    return candidate


def create_app(db: Session, data: AppCreate, creator_id: int) -> App:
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
    app = db.query(App).filter(App.slug == slug).first()
    if app is None:
        raise _not_found("APP_NOT_FOUND", f"No app with slug '{slug}'")
    return app


def _can_see_drafts(viewer: User | None) -> bool:
    return viewer is not None and viewer.is_admin


def get_app(db: Session, slug: str, viewer: User | None) -> App:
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
    q = db.query(App)
    if not (include_unpublished and _can_see_drafts(viewer)):
        q = q.filter(App.is_published.is_(True))
    return q


def _paginate(q, page: int, limit: int) -> PaginatedApps:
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
