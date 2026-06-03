"""Tests for admin app routes — Phase 3: create, update, delete."""
import io


def _tokens(client):
    a = client.post("/api/auth/register", json={
        "username": "admin", "email": "admin@e.com", "password": "test1234"}).json()
    u = client.post("/api/auth/register", json={
        "username": "bob", "email": "bob@e.com", "password": "test1234"}).json()
    return a["access_token"], u["access_token"]


def test_create_app_requires_admin(client):
    _, user_token = _tokens(client)
    r = client.post("/api/admin/apps", headers={"Authorization": f"Bearer {user_token}"},
                     json={"name": "Nope"})
    assert r.status_code == 403
    assert r.json()["detail"]["code"] == "FORBIDDEN"


def test_create_app_happy_path(client):
    admin, _ = _tokens(client)
    r = client.post("/api/admin/apps", headers={"Authorization": f"Bearer {admin}"},
                     json={"name": "Brand New", "tagline": "hi"})
    assert r.status_code == 201
    body = r.json()
    assert body["slug"] == "brand-new"
    assert body["is_published"] is False


def test_update_and_delete_app(client):
    admin, _ = _tokens(client)
    client.post("/api/admin/apps", headers={"Authorization": f"Bearer {admin}"},
                json={"name": "Temp"})
    pr = client.patch("/api/admin/apps/temp", headers={"Authorization": f"Bearer {admin}"},
                       json={"is_featured": True, "is_published": True})
    assert pr.status_code == 200
    assert pr.json()["is_featured"] is True
    dr = client.delete("/api/admin/apps/temp", headers={"Authorization": f"Bearer {admin}"})
    assert dr.status_code == 204
    assert client.get("/api/apps/temp").status_code == 404


def test_update_unknown_app_404(client):
    admin, _ = _tokens(client)
    r = client.patch("/api/admin/apps/ghost", headers={"Authorization": f"Bearer {admin}"},
                      json={"tagline": "x"})
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "APP_NOT_FOUND"


def test_icon_upload_sets_icon_url_and_replaces(client, tmp_uploads):
    admin, _ = _tokens(client)
    client.post("/api/admin/apps", headers={"Authorization": f"Bearer {admin}"},
                json={"name": "Iconic"})
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 64
    r = client.post(
        "/api/admin/apps/iconic/icon",
        headers={"Authorization": f"Bearer {admin}"},
        files={"file": ("logo.png", io.BytesIO(png), "image/png")},
    )
    assert r.status_code == 200
    assert r.json()["icon_url"].startswith("/uploads/icons/")


def test_icon_upload_rejects_bad_type(client, tmp_uploads):
    admin, _ = _tokens(client)
    client.post("/api/admin/apps", headers={"Authorization": f"Bearer {admin}"},
                json={"name": "BadIcon"})
    r = client.post(
        "/api/admin/apps/badicon/icon",
        headers={"Authorization": f"Bearer {admin}"},
        files={"file": ("x.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
    )
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "INVALID_FILE_TYPE"
