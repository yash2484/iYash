"""Version service — Phase 3b: app release version management."""
import logging

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.models import AppVersion
from app.schemas import AppVersionCreate, AppVersionUpdate
from app.services import app_service, file_service

_log = logging.getLogger(__name__)


def _version_or_404(db: Session, version_id: int) -> AppVersion:
    """Fetch an AppVersion by id or raise 404 VERSION_NOT_FOUND."""
    version = db.get(AppVersion, version_id)
    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"detail": f"No version {version_id}", "code": "VERSION_NOT_FOUND"},
        )
    return version


def add_version(db: Session, app_slug: str, data: AppVersionCreate, upload: UploadFile) -> AppVersion:
    """Upload a release file and create an AppVersion row for the given app.

    Raises:
        HTTPException 404 APP_NOT_FOUND, 400 INVALID_FILE_TYPE, 413 FILE_TOO_LARGE.
    """
    app = app_service.get_app_any(db, app_slug)
    saved = file_service.save_upload(upload, "releases")
    version = AppVersion(
        app_id=app.id,
        version_string=data.version_string,
        changelog=data.changelog,
        platform=data.platform,
        file_path=saved.url,
        file_size=saved.size,
        sha256_hash=saved.sha256,
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    return version


def update_version(db: Session, version_id: int, data: AppVersionUpdate) -> AppVersion:
    """Apply a partial update (changelog) to a version.

    Raises:
        HTTPException 404 VERSION_NOT_FOUND.
    """
    version = _version_or_404(db, version_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(version, field, value)
    db.commit()
    db.refresh(version)
    return version


def delete_version(db: Session, version_id: int) -> None:
    """Delete a version row and best-effort remove its release file.

    Raises:
        HTTPException 404 VERSION_NOT_FOUND.
    """
    version = _version_or_404(db, version_id)
    file_path = version.file_path
    db.delete(version)
    db.commit()
    try:
        file_service.delete_file(file_path)
    except Exception as exc:  # best-effort: a locked file must not break the delete
        _log.warning("Could not delete release file %s: %s", file_path, exc)
