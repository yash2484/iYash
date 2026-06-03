import io
import os

import pytest
from fastapi import HTTPException, UploadFile
from app.services import app_service, version_service
from app.schemas import AppCreate, AppVersionCreate
from app.models import User, Download


def _admin(db):
    u = User(username="admin", email="a@e.com", hashed_password="x", is_admin=True)
    db.add(u); db.commit(); db.refresh(u)
    return u


def _published_app(db, admin, name="Game"):
    app = app_service.create_app(db, AppCreate(name=name), admin.id)
    app.is_published = True
    db.commit()
    return app


def _zip(name="game.zip"):
    return UploadFile(filename=name, file=io.BytesIO(b"PK\x03\x04gamedata"),
                      headers={"content-type": "application/zip"})


def test_register_download_resolves_latest_and_increments(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="1.0.0"), _zip())
    v2 = version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="2.0.0"), _zip("game2.zip"))
    path, filename = app_service.register_download(db_session, app.slug, None, None, "1.2.3.4", "pytest-UA")
    assert os.path.isfile(path)
    assert filename == "game2.zip"          # latest version, uuid prefix stripped
    db_session.refresh(app); db_session.refresh(v2)
    assert app.download_count == 1
    assert v2.download_count == 1
    assert db_session.query(Download).count() == 1
    row = db_session.query(Download).first()
    assert row.ip_address == "1.2.3.4"
    assert row.user_agent == "pytest-UA"
    assert row.version_id == v2.id


def test_register_download_specific_version(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    v1 = version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="1.0.0"), _zip())
    version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="2.0.0"), _zip("game2.zip"))
    _, filename = app_service.register_download(db_session, app.slug, v1.id, None, None, None)
    assert filename == "game.zip"


def test_register_download_no_release_404(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)   # no versions
    with pytest.raises(HTTPException) as exc:
        app_service.register_download(db_session, app.slug, None, None, None, None)
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "NO_RELEASE_AVAILABLE"


def test_register_download_unknown_version_404(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="1.0.0"), _zip())
    with pytest.raises(HTTPException) as exc:
        app_service.register_download(db_session, app.slug, 9999, None, None, None)
    assert exc.value.detail["code"] == "NO_RELEASE_AVAILABLE"


def test_register_download_logs_authenticated_user(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="1.0.0"), _zip())
    app_service.register_download(db_session, app.slug, None, admin, None, None)
    row = db_session.query(Download).first()
    assert row.user_id == admin.id


def test_register_download_missing_file_on_disk_404(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    v = version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="1.0.0"), _zip())
    os.remove(os.path.join(str(tmp_uploads), "releases", os.path.basename(v.file_path)))
    with pytest.raises(HTTPException) as exc:
        app_service.register_download(db_session, app.slug, None, None, None, None)
    assert exc.value.detail["code"] == "NO_RELEASE_AVAILABLE"
    db_session.refresh(app)
    assert app.download_count == 0   # no counter bump when the file is gone


def test_register_download_draft_hidden_404(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = app_service.create_app(db_session, AppCreate(name="Draft"), admin.id)  # unpublished
    version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="1.0.0"), _zip())
    with pytest.raises(HTTPException) as exc:
        app_service.register_download(db_session, app.slug, None, None, None, None)  # anonymous viewer
    assert exc.value.detail["code"] == "APP_NOT_FOUND"
