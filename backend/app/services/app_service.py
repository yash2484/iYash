"""App service — Phase 3: CRUD, search, slug generation, rating recalculation."""
import math

from fastapi import HTTPException, status
from sqlalchemy import case, func, or_
from sqlalchemy.orm import Session

from app.models import App, Category, User
from app.schemas import AppCreate, AppUpdate
from app.schemas.app import AppListItem, PaginatedApps
from app.services import file_service
from app.utils.slug import slugify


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
