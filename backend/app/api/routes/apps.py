"""Public app routes — Phase 3: list, detail, search, categories."""
from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_optional
from app.database import get_db
from app.models import User
from app.schemas import AppResponse
from app.schemas.app import PaginatedApps
from app.schemas.category import CategoryWithCount
from app.services import app_service
from app.config import get_settings
from app.utils.qrcode_util import build_qr_png

router = APIRouter()


@router.get("/search", response_model=PaginatedApps)
async def search_apps(
    q: str = Query(default=""),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    return app_service.search_apps(db, q, page=page, limit=limit, viewer=viewer)


@router.get("/categories", response_model=list[CategoryWithCount])
async def list_categories(db: Session = Depends(get_db)):
    return app_service.list_categories(db)


@router.get("", response_model=PaginatedApps)
async def list_apps(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    category: str | None = Query(default=None),
    sort: str = Query(default="newest"),
    featured: bool | None = Query(default=None),
    include_unpublished: bool = Query(default=False),
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    return app_service.list_apps(
        db, page=page, limit=limit, category=category, sort=sort,
        featured=featured, include_unpublished=include_unpublished, viewer=viewer,
    )


@router.get("/{slug}", response_model=AppResponse)
async def get_app(
    slug: str,
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    return app_service.get_app(db, slug, viewer)


@router.get("/{slug}/qr")
async def app_qr_code(
    slug: str,
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    app = app_service.get_app(db, slug, viewer)
    settings = get_settings()
    png = build_qr_png(f"{settings.APP_URL}/apps/{app.slug}")
    return Response(content=png, media_type="image/png")


@router.get("/{slug}/download")
async def download_app(
    slug: str,
    request: Request,
    version_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    path, filename = app_service.register_download(
        db, slug, version_id, viewer,
        request.client.host if request.client else None,
        request.headers.get("user-agent"),
    )
    return FileResponse(path, filename=filename, media_type="application/octet-stream")
