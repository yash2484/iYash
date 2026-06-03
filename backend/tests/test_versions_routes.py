import io


def _setup(client):
    admin = client.post("/api/auth/register", json={
        "username": "admin", "email": "a@e.com", "password": "test1234"}).json()
    user = client.post("/api/auth/register", json={
        "username": "bob", "email": "b@e.com", "password": "test1234"}).json()
    at = admin["access_token"]
    slug = client.post("/api/admin/apps", headers={"Authorization": f"Bearer {at}"},
                       json={"name": "Game"}).json()["slug"]
    return at, user["access_token"], slug


def _zip():
    return ("game.zip", io.BytesIO(b"PK\x03\x04gamedata"), "application/zip")


def test_upload_version_requires_admin(client, tmp_uploads):
    _, user_token, slug = _setup(client)
    r = client.post(f"/api/versions/{slug}", headers={"Authorization": f"Bearer {user_token}"},
                    data={"version_string": "1.0.0"}, files={"file": _zip()})
    assert r.status_code == 403
    assert r.json()["detail"]["code"] == "FORBIDDEN"


def test_upload_version_happy_path(client, tmp_uploads):
    at, _, slug = _setup(client)
    r = client.post(f"/api/versions/{slug}", headers={"Authorization": f"Bearer {at}"},
                    data={"version_string": "1.2.0", "platform": "web", "changelog": "hi"},
                    files={"file": _zip()})
    assert r.status_code == 201
    body = r.json()
    assert body["version_string"] == "1.2.0"
    assert body["file_path"].startswith("/uploads/releases/")
    assert len(body["sha256_hash"]) == 64


def test_patch_and_delete_version(client, tmp_uploads):
    at, _, slug = _setup(client)
    vid = client.post(f"/api/versions/{slug}", headers={"Authorization": f"Bearer {at}"},
                      data={"version_string": "1.0.0"}, files={"file": _zip()}).json()["id"]
    pr = client.patch(f"/api/versions/{vid}", headers={"Authorization": f"Bearer {at}"},
                      json={"changelog": "edited"})
    assert pr.status_code == 200
    assert pr.json()["changelog"] == "edited"
    dr = client.delete(f"/api/versions/{vid}", headers={"Authorization": f"Bearer {at}"})
    assert dr.status_code == 204


def test_delete_unknown_version_404(client):
    at, _, _ = _setup(client)
    r = client.delete("/api/versions/999", headers={"Authorization": f"Bearer {at}"})
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "VERSION_NOT_FOUND"
