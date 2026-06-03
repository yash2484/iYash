import io
import hashlib
import pytest
from fastapi import HTTPException, UploadFile
from app.services import file_service


def _upload(name: str, data: bytes, content_type: str) -> UploadFile:
    return UploadFile(filename=name, file=io.BytesIO(data), headers={"content-type": content_type})


def test_save_icon_returns_metadata_and_writes_file(tmp_uploads):
    data = b"\x89PNG\r\n\x1a\n" + b"0" * 100
    saved = file_service.save_upload(_upload("logo.png", data, "image/png"), "icons")
    assert saved.url.startswith("/uploads/icons/")
    assert saved.url.endswith("_logo.png")
    assert saved.size == len(data)
    assert saved.sha256 == hashlib.sha256(data).hexdigest()
    assert saved.original_name == "logo.png"
    on_disk = tmp_uploads / "icons" / saved.url.split("/")[-1]
    assert on_disk.read_bytes() == data


def test_reject_bad_extension(tmp_uploads):
    with pytest.raises(HTTPException) as exc:
        file_service.save_upload(_upload("evil.exe", b"x", "image/png"), "icons")
    assert exc.value.status_code == 400
    assert exc.value.detail["code"] == "INVALID_FILE_TYPE"


def test_reject_bad_mime_for_image_kind(tmp_uploads):
    with pytest.raises(HTTPException) as exc:
        file_service.save_upload(_upload("logo.png", b"x", "text/plain"), "icons")
    assert exc.value.status_code == 400
    assert exc.value.detail["code"] == "INVALID_FILE_TYPE"


def test_release_accepts_octet_stream(tmp_uploads):
    saved = file_service.save_upload(_upload("app.apk", b"DEX" + b"0" * 50, "application/octet-stream"), "releases")
    assert saved.url.startswith("/uploads/releases/")


def test_reject_too_large(tmp_uploads, monkeypatch):
    monkeypatch.setitem(file_service.MAX_BYTES, "icons", 10)
    with pytest.raises(HTTPException) as exc:
        file_service.save_upload(_upload("logo.png", b"0" * 50, "image/png"), "icons")
    assert exc.value.status_code == 413
    assert exc.value.detail["code"] == "FILE_TOO_LARGE"


def test_delete_file_removes_and_is_idempotent(tmp_uploads):
    saved = file_service.save_upload(_upload("logo.png", b"\x89PNG" + b"0" * 20, "image/png"), "icons")
    on_disk = tmp_uploads / "icons" / saved.url.split("/")[-1]
    assert on_disk.exists()
    file_service.delete_file(saved.url)
    assert not on_disk.exists()
    file_service.delete_file(saved.url)  # second call: no error
    file_service.delete_file(None)       # no error


def test_delete_file_path_traversal_is_noop(tmp_uploads):
    # Attempts to escape UPLOAD_DIR must be silently ignored, never raise.
    file_service.delete_file("/uploads/../../../etc/passwd")
    file_service.delete_file("../../secret.txt")
    file_service.delete_file("D:\\\\other\\\\drive\\\\file.txt")
