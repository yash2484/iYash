"""Version management routes — Phase 3b."""
from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.database import get_db
from app.models import User
from app.schemas import AppVersionCreate, AppVersionResponse, AppVersionUpdate
from app.services import version_service

router = APIRouter()


@router.post("/{app_slug}", response_model=AppVersionResponse, status_code=status.HTTP_201_CREATED)
async def upload_version(
    app_slug: str,
    version_string: str = Form(...),
    changelog: str | None = Form(default=None),
    platform: str | None = Form(default=None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    data = AppVersionCreate(version_string=version_string, changelog=changelog, platform=platform)
    return version_service.add_version(db, app_slug, data, file)


@router.patch("/{version_id}", response_model=AppVersionResponse)
async def update_version(
    version_id: int,
    data: AppVersionUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return version_service.update_version(db, version_id, data)


@router.delete("/{version_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_version(
    version_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    version_service.delete_version(db, version_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
