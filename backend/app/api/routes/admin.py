"""Admin routes — Phase 3: app CRUD, file uploads, featured/published toggles."""
from fastapi import APIRouter, Depends, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.database import get_db
from app.models import User
from app.schemas import AppCreate, AppResponse, AppUpdate
from app.services import app_service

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
