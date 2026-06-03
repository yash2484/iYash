import io
import pytest
from fastapi import HTTPException, UploadFile
from app.services import screenshot_service, app_service
from app.schemas import AppCreate, ScreenshotUpdate
from app.models import User, Screenshot


def _admin(db):
    u = User(username="admin", email="a@e.com", hashed_password="x", is_admin=True)
    db.add(u); db.commit(); db.refresh(u)
    return u


def _app(db, admin, name="My App"):
    return app_service.create_app(db, AppCreate(name=name), admin.id)


def _png(name="shot.png"):
    return UploadFile(filename=name, file=io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"0" * 32),
                      headers={"content-type": "image/png"})


def test_add_screenshot_appends_in_order(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    s0 = screenshot_service.add_screenshot(db_session, app.slug, _png(), caption="first")
    s1 = screenshot_service.add_screenshot(db_session, app.slug, _png(), caption="second")
    assert s0.sort_order == 0
    assert s1.sort_order == 1
    assert s0.file_path.startswith("/uploads/screenshots/")
    assert s0.caption == "first"


def test_add_screenshot_unknown_app_404(db_session, tmp_uploads):
    with pytest.raises(HTTPException) as exc:
        screenshot_service.add_screenshot(db_session, "ghost", _png(), caption=None)
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "APP_NOT_FOUND"


def test_add_screenshot_bad_type_400(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    bad = UploadFile(filename="x.exe", file=io.BytesIO(b"MZ"), headers={"content-type": "application/octet-stream"})
    with pytest.raises(HTTPException) as exc:
        screenshot_service.add_screenshot(db_session, app.slug, bad, caption=None)
    assert exc.value.detail["code"] == "INVALID_FILE_TYPE"


def test_update_screenshot_caption(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    s = screenshot_service.add_screenshot(db_session, app.slug, _png(), caption="old")
    updated = screenshot_service.update_screenshot(db_session, s.id, ScreenshotUpdate(caption="new"))
    assert updated.caption == "new"


def test_update_screenshot_unknown_404(db_session):
    with pytest.raises(HTTPException) as exc:
        screenshot_service.update_screenshot(db_session, 999, ScreenshotUpdate(caption="x"))
    assert exc.value.detail["code"] == "SCREENSHOT_NOT_FOUND"


def test_reorder_screenshots(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    a = screenshot_service.add_screenshot(db_session, app.slug, _png(), caption="a")
    b = screenshot_service.add_screenshot(db_session, app.slug, _png(), caption="b")
    c = screenshot_service.add_screenshot(db_session, app.slug, _png(), caption="c")
    result = screenshot_service.reorder_screenshots(db_session, app.slug, [c.id, a.id, b.id])
    assert [s.id for s in result] == [c.id, a.id, b.id]
    assert {s.id: s.sort_order for s in result} == {c.id: 0, a.id: 1, b.id: 2}


def test_reorder_with_foreign_id_404(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    s = screenshot_service.add_screenshot(db_session, app.slug, _png(), caption="a")
    with pytest.raises(HTTPException) as exc:
        screenshot_service.reorder_screenshots(db_session, app.slug, [s.id, 9999])
    assert exc.value.detail["code"] == "SCREENSHOT_NOT_FOUND"


def test_delete_screenshot_removes_row(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    s = screenshot_service.add_screenshot(db_session, app.slug, _png(), caption="a")
    screenshot_service.delete_screenshot(db_session, s.id)
    assert db_session.get(Screenshot, s.id) is None
