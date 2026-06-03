"""Screenshot management routes — Phase 3b."""
from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.database import get_db
from app.models import User
from app.schemas import ScreenshotReorder, ScreenshotResponse, ScreenshotUpdate
from app.services import screenshot_service

router = APIRouter()


@router.post("/{app_slug}", response_model=ScreenshotResponse, status_code=status.HTTP_201_CREATED)
async def upload_screenshot(
    app_slug: str,
    caption: str | None = Form(default=None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return screenshot_service.add_screenshot(db, app_slug, file, caption)


@router.put("/{app_slug}/reorder", response_model=list[ScreenshotResponse])
async def reorder_screenshots(
    app_slug: str,
    data: ScreenshotReorder,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return screenshot_service.reorder_screenshots(db, app_slug, data.ordered_ids)


@router.patch("/{screenshot_id}", response_model=ScreenshotResponse)
async def update_screenshot(
    screenshot_id: int,
    data: ScreenshotUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return screenshot_service.update_screenshot(db, screenshot_id, data)


@router.delete("/{screenshot_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_screenshot(
    screenshot_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    screenshot_service.delete_screenshot(db, screenshot_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
