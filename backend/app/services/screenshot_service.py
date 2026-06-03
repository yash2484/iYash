"""Screenshot service — Phase 3b: screenshot upload, reorder, delete."""
import logging

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.models import Screenshot
from app.schemas import ScreenshotUpdate
from app.services import app_service, file_service

_log = logging.getLogger(__name__)


def _screenshot_or_404(db: Session, screenshot_id: int) -> Screenshot:
    """Fetch a Screenshot by id or raise 404 SCREENSHOT_NOT_FOUND."""
    shot = db.get(Screenshot, screenshot_id)
    if shot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"detail": f"No screenshot {screenshot_id}", "code": "SCREENSHOT_NOT_FOUND"},
        )
    return shot


def add_screenshot(db: Session, app_slug: str, upload: UploadFile, caption: str | None) -> Screenshot:
    """Upload an image and append a Screenshot at the next sort_order.

    Raises:
        HTTPException 404 APP_NOT_FOUND, 400 INVALID_FILE_TYPE, 413 FILE_TOO_LARGE.
    """
    app = app_service.get_app_any(db, app_slug)
    saved = file_service.save_upload(upload, "screenshots")
    next_order = max((s.sort_order for s in app.screenshots), default=-1) + 1
    shot = Screenshot(app_id=app.id, file_path=saved.url, caption=caption, sort_order=next_order)
    db.add(shot)
    db.commit()
    db.refresh(shot)
    return shot


def update_screenshot(db: Session, screenshot_id: int, data: ScreenshotUpdate) -> Screenshot:
    """Apply a partial update (caption/sort_order) to a screenshot.

    Raises:
        HTTPException 404 SCREENSHOT_NOT_FOUND.
    """
    shot = _screenshot_or_404(db, screenshot_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(shot, field, value)
    db.commit()
    db.refresh(shot)
    return shot


def reorder_screenshots(db: Session, app_slug: str, ordered_ids: list[int]) -> list[Screenshot]:
    """Set sort_order to match the position of each id in ordered_ids.

    Every id must belong to the app.

    Raises:
        HTTPException 404 APP_NOT_FOUND, 404 SCREENSHOT_NOT_FOUND (foreign id).
    """
    app = app_service.get_app_any(db, app_slug)
    by_id = {s.id: s for s in app.screenshots}
    for sid in ordered_ids:
        if sid not in by_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"detail": f"Screenshot {sid} not on this app", "code": "SCREENSHOT_NOT_FOUND"},
            )
    for index, sid in enumerate(ordered_ids):
        by_id[sid].sort_order = index
    db.commit()
    return sorted((by_id[sid] for sid in ordered_ids), key=lambda s: s.sort_order)


def delete_screenshot(db: Session, screenshot_id: int) -> None:
    """Delete a screenshot row and best-effort remove its image file.

    Raises:
        HTTPException 404 SCREENSHOT_NOT_FOUND.
    """
    shot = _screenshot_or_404(db, screenshot_id)
    file_path = shot.file_path
    db.delete(shot)
    db.commit()
    try:
        file_service.delete_file(file_path)
    except Exception as exc:  # best-effort
        _log.warning("Could not delete screenshot file %s: %s", file_path, exc)
