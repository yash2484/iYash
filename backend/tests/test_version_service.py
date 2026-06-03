import io
import pytest
from fastapi import HTTPException, UploadFile
from app.services import version_service, app_service
from app.schemas import AppCreate, AppVersionCreate, AppVersionUpdate
from app.models import User, AppVersion


def _admin(db):
    u = User(username="admin", email="a@e.com", hashed_password="x", is_admin=True)
    db.add(u); db.commit(); db.refresh(u)
    return u


def _app(db, admin, name="My App"):
    return app_service.create_app(db, AppCreate(name=name), admin.id)


def _upload(name="app.zip", data=b"PK\x03\x04zip", ct="application/zip"):
    return UploadFile(filename=name, file=io.BytesIO(data), headers={"content-type": ct})


def test_add_version_stores_file_and_hash(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    v = version_service.add_version(
        db_session, app.slug,
        AppVersionCreate(version_string="1.0.0", changelog="first", platform="web"),
        _upload(),
    )
    assert v.id is not None
    assert v.app_id == app.id
    assert v.version_string == "1.0.0"
    assert v.file_path.startswith("/uploads/releases/")
    assert v.file_size == len(b"PK\x03\x04zip")
    assert len(v.sha256_hash) == 64


def test_add_version_unknown_app_404(db_session, tmp_uploads):
    with pytest.raises(HTTPException) as exc:
        version_service.add_version(
            db_session, "ghost", AppVersionCreate(version_string="1.0.0"), _upload()
        )
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "APP_NOT_FOUND"


def test_add_version_bad_file_type_400(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    with pytest.raises(HTTPException) as exc:
        version_service.add_version(
            db_session, app.slug, AppVersionCreate(version_string="1.0.0"),
            _upload(name="evil.bat", ct="application/octet-stream"),
        )
    assert exc.value.status_code == 400
    assert exc.value.detail["code"] == "INVALID_FILE_TYPE"


def test_update_version_changelog(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    v = version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="1.0.0"), _upload())
    updated = version_service.update_version(db_session, v.id, AppVersionUpdate(changelog="patched"))
    assert updated.changelog == "patched"
    assert updated.version_string == "1.0.0"


def test_update_version_unknown_404(db_session):
    with pytest.raises(HTTPException) as exc:
        version_service.update_version(db_session, 999, AppVersionUpdate(changelog="x"))
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "VERSION_NOT_FOUND"


def test_delete_version_removes_row(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    v = version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="1.0.0"), _upload())
    version_service.delete_version(db_session, v.id)
    assert db_session.get(AppVersion, v.id) is None
