import io


def _setup(client):
    admin = client.post("/api/auth/register", json={
        "username": "admin", "email": "a@e.com", "password": "test1234"}).json()
    at = admin["access_token"]
    slug = client.post("/api/admin/apps", headers={"Authorization": f"Bearer {at}"},
                       json={"name": "Game"}).json()["slug"]
    client.patch(f"/api/admin/apps/{slug}", headers={"Authorization": f"Bearer {at}"},
                 json={"is_published": True})
    return at, slug


def _upload_version(client, at, slug):
    return client.post(f"/api/versions/{slug}", headers={"Authorization": f"Bearer {at}"},
                       data={"version_string": "1.0.0"},
                       files={"file": ("game.zip", io.BytesIO(b"PK\x03\x04gamedata"), "application/zip")})


def test_download_returns_file_and_counts(client, tmp_uploads):
    at, slug = _setup(client)
    _upload_version(client, at, slug)
    r = client.get(f"/api/apps/{slug}/download")
    assert r.status_code == 200
    assert r.content == b"PK\x03\x04gamedata"
    assert "attachment" in r.headers["content-disposition"]
    assert "game.zip" in r.headers["content-disposition"]
    # counter bumped (visible on app detail)
    detail = client.get(f"/api/apps/{slug}").json()
    assert detail["download_count"] == 1


def test_download_no_release_404(client, tmp_uploads):
    at, slug = _setup(client)   # published, but no version uploaded
    r = client.get(f"/api/apps/{slug}/download")
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "NO_RELEASE_AVAILABLE"


def test_download_unknown_app_404(client, tmp_uploads):
    r = client.get("/api/apps/ghost/download")
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "APP_NOT_FOUND"
