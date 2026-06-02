"""File service — Phase 3: upload validation, storage, SHA-256 hashing, deletion."""
import hashlib
import os
import re
import uuid
from dataclasses import dataclass

from fastapi import HTTPException, UploadFile, status

from app.config import get_settings

ALLOWED_EXTENSIONS = {
    "icons": {".png", ".jpg", ".jpeg", ".svg", ".webp"},
    "screenshots": {".png", ".jpg", ".jpeg", ".webp", ".gif"},
    "releases": {".zip", ".gz", ".tgz", ".apk", ".exe", ".dmg", ".deb", ".appimage", ".py", ".sh", ".js"},
    "avatars": {".png", ".jpg", ".jpeg", ".webp"},
}

# Strict MIME check only for image kinds (reliable). Releases are binary blobs;
# browsers/CLIs send octet-stream — we enforce extension there, MIME permissively.
ALLOWED_MIME = {
    "icons": {"image/png", "image/jpeg", "image/svg+xml", "image/webp"},
    "screenshots": {"image/png", "image/jpeg", "image/webp", "image/gif"},
    "avatars": {"image/png", "image/jpeg", "image/webp"},
}

MAX_BYTES = {
    "icons": 5 * 1024 * 1024,
    "screenshots": 10 * 1024 * 1024,
    "releases": 500 * 1024 * 1024,
    "avatars": 2 * 1024 * 1024,
}

_CHUNK = 1024 * 1024


@dataclass
class SavedFile:
    url: str
    path: str
    size: int
    sha256: str
    original_name: str


def _bad_type(msg: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail={"detail": msg, "code": "INVALID_FILE_TYPE"},
    )


def _too_large(kind: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
        detail={"detail": f"File exceeds the {kind} size limit", "code": "FILE_TOO_LARGE"},
    )


def _sanitize(name: str) -> str:
    base = os.path.basename(name or "file")
    return re.sub(r"[^A-Za-z0-9._-]", "_", base) or "file"


def validate_upload(upload: UploadFile, kind: str) -> None:
    """Validate extension (all kinds) and MIME (image kinds only)."""
    if kind not in ALLOWED_EXTENSIONS:
        raise _bad_type(f"Unknown upload kind: {kind}")
    ext = os.path.splitext(upload.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS[kind]:
        raise _bad_type(f"Extension '{ext}' not allowed for {kind}")
    if kind in ALLOWED_MIME and upload.content_type not in ALLOWED_MIME[kind]:
        raise _bad_type(f"Content-type '{upload.content_type}' not allowed for {kind}")


def save_upload(upload: UploadFile, kind: str) -> SavedFile:
    """Validate, then stream the upload to disk under UPLOAD_DIR/<kind>/,
    enforcing the per-kind byte cap and computing SHA-256 as it writes."""
    validate_upload(upload, kind)
    settings = get_settings()
    dest_dir = os.path.join(settings.UPLOAD_DIR, kind)
    os.makedirs(dest_dir, exist_ok=True)

    safe = _sanitize(upload.filename)
    filename = f"{uuid.uuid4().hex}_{safe}"
    disk_path = os.path.join(dest_dir, filename)

    hasher = hashlib.sha256()
    size = 0
    cap = MAX_BYTES[kind]
    upload.file.seek(0)
    try:
        with open(disk_path, "wb") as out:
            while True:
                chunk = upload.file.read(_CHUNK)
                if not chunk:
                    break
                size += len(chunk)
                if size > cap:
                    raise _too_large(kind)
                hasher.update(chunk)
                out.write(chunk)
    except Exception:
        if os.path.exists(disk_path):
            os.remove(disk_path)
        raise

    return SavedFile(
        url=f"/uploads/{kind}/{filename}",
        path=disk_path,
        size=size,
        sha256=hasher.hexdigest(),
        original_name=os.path.basename(upload.filename or safe),
    )


def resolve_path(url_or_path: str | None) -> str | None:
    """Resolve a stored `/uploads/...` URL (or disk path) to an absolute disk
    path inside UPLOAD_DIR. Returns None if empty or the path escapes UPLOAD_DIR
    (path-traversal guard). Does not check existence."""
    if not url_or_path:
        return None
    settings = get_settings()
    upload_root = os.path.abspath(settings.UPLOAD_DIR)
    if url_or_path.startswith("/uploads/"):
        rel = url_or_path[len("/uploads/"):]
        candidate = os.path.abspath(os.path.join(upload_root, rel))
    else:
        candidate = os.path.abspath(url_or_path)
    try:
        common = os.path.commonpath([upload_root, candidate])
    except ValueError:
        return None  # different drives — definitely not inside upload_root
    return candidate if common == upload_root else None


def delete_file(url_or_path: str | None) -> None:
    """Delete a stored file given its public URL or disk path. No-op if the
    file is missing or the resolved path escapes UPLOAD_DIR (path-traversal guard)."""
    candidate = resolve_path(url_or_path)
    if candidate and os.path.isfile(candidate):
        os.remove(candidate)
