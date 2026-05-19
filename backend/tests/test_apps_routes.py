"""Tests for public app routes — Phase 3: list, search, categories, detail."""


def _admin_token(client):
    r = client.post("/api/auth/register", json={
        "username": "admin", "email": "admin@e.com", "password": "test1234"})
    return r.json()["access_token"]


def _make_app(client, token, name, publish=True):
    r = client.post("/api/admin/apps", headers={"Authorization": f"Bearer {token}"},
                     json={"name": name})
    slug = r.json()["slug"]
    if publish:
        client.patch(f"/api/admin/apps/{slug}", headers={"Authorization": f"Bearer {token}"},
                     json={"is_published": True})
    return slug


def test_list_apps_returns_paginated(client):
    token = _admin_token(client)
    _make_app(client, token, "First")
    r = client.get("/api/apps")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1
    assert body["items"][0]["slug"] == "first"
    assert {"items", "total", "page", "limit", "pages"} <= body.keys()


def test_categories_route_resolves_before_slug(client):
    _admin_token(client)
    r = client.get("/api/apps/categories")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_search_route(client):
    token = _admin_token(client)
    _make_app(client, token, "Calculator")
    r = client.get("/api/apps/search", params={"q": "calc"})
    assert r.status_code == 200
    assert r.json()["total"] == 1


def test_detail_route_and_draft_hidden(client):
    token = _admin_token(client)
    _make_app(client, token, "Visible")
    slug = _make_app(client, token, "Secret", publish=False)
    assert client.get("/api/apps/visible").status_code == 200
    assert client.get(f"/api/apps/{slug}").status_code == 404
    assert client.get(f"/api/apps/{slug}",
                       headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_detail_unknown_404(client):
    r = client.get("/api/apps/nope")
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "APP_NOT_FOUND"
