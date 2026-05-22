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


def _png():
    return ("shot.png", io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"0" * 32), "image/png")


def _add(client, at, slug, caption="c"):
    return client.post(f"/api/screenshots/{slug}", headers={"Authorization": f"Bearer {at}"},
                       data={"caption": caption}, files={"file": _png()})


def test_add_screenshot_requires_admin(client, tmp_uploads):
    _, user_token, slug = _setup(client)
    r = client.post(f"/api/screenshots/{slug}", headers={"Authorization": f"Bearer {user_token}"},
                    data={"caption": "x"}, files={"file": _png()})
    assert r.status_code == 403
    assert r.json()["detail"]["code"] == "FORBIDDEN"


def test_add_screenshot_happy_path(client, tmp_uploads):
    at, _, slug = _setup(client)
    r = _add(client, at, slug, caption="hello")
    assert r.status_code == 201
    body = r.json()
    assert body["caption"] == "hello"
    assert body["file_path"].startswith("/uploads/screenshots/")
    assert body["sort_order"] == 0


def test_reorder_screenshots(client, tmp_uploads):
    at, _, slug = _setup(client)
    a = _add(client, at, slug, "a").json()["id"]
    b = _add(client, at, slug, "b").json()["id"]
    r = client.put(f"/api/screenshots/{slug}/reorder", headers={"Authorization": f"Bearer {at}"},
                   json={"ordered_ids": [b, a]})
    assert r.status_code == 200
    assert [s["id"] for s in r.json()] == [b, a]


def test_patch_and_delete_screenshot(client, tmp_uploads):
    at, _, slug = _setup(client)
    sid = _add(client, at, slug, "a").json()["id"]
    pr = client.patch(f"/api/screenshots/{sid}", headers={"Authorization": f"Bearer {at}"},
                      json={"caption": "renamed"})
    assert pr.status_code == 200
    assert pr.json()["caption"] == "renamed"
    dr = client.delete(f"/api/screenshots/{sid}", headers={"Authorization": f"Bearer {at}"})
    assert dr.status_code == 204
