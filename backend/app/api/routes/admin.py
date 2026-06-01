"""Admin routes — Phase 3: app CRUD, file uploads, featured/published toggles."""
from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.database import get_db
from app.models import User
from app.schemas import AppCreate, AppResponse, AppUpdate
from app.services import app_service, file_service
from app.services import stats_service
from app.schemas.stats import (
    CategoryBreakdownItem, DownloadsTimePoint, StatsOverview, TopApps,
)

router = APIRouter()


@router.post("/apps", response_model=AppResponse, status_code=status.HTTP_201_CREATED)
async def create_app(
    data: AppCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return app_service.create_app(db, data, admin.id)


@router.patch("/apps/{slug}", response_model=AppResponse)
async def update_app(
    slug: str,
    data: AppUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return app_service.update_app(db, slug, data)


@router.delete("/apps/{slug}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_app(
    slug: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    app_service.delete_app(db, slug)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/apps/{slug}/icon", response_model=AppResponse)
async def upload_icon(
    slug: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    app = app_service.get_app(db, slug, admin)
    old_icon = app.icon_url
    saved = file_service.save_upload(file, "icons")
    updated = app_service.update_app(db, slug, AppUpdate(icon_url=saved.url))
    if old_icon:
        file_service.delete_file(old_icon)
    return updated


@router.get("/stats/overview", response_model=StatsOverview)
async def stats_overview(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return stats_service.overview(db)


@router.get("/stats/top-apps", response_model=TopApps)
async def stats_top_apps(
    n: int = Query(default=5, ge=1, le=50),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return stats_service.top_apps(db, n)


@router.get("/stats/downloads", response_model=list[DownloadsTimePoint])
async def stats_downloads(
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return stats_service.downloads_by_day(db, days)


@router.get("/stats/categories", response_model=list[CategoryBreakdownItem])
async def stats_categories(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return stats_service.category_breakdown(db)
