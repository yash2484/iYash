"""Tests for admin stats routes — Phase 3c."""


def _setup(client):
    admin = client.post("/api/auth/register", json={
        "username": "admin", "email": "a@e.com", "password": "test1234"}).json()
    user = client.post("/api/auth/register", json={
        "username": "bob", "email": "b@e.com", "password": "test1234"}).json()
    at = admin["access_token"]
    client.post("/api/admin/apps", headers={"Authorization": f"Bearer {at}"}, json={"name": "Game"})
    return at, user["access_token"]


def test_stats_requires_admin(client):
    _, user_token = _setup(client)
    r = client.get("/api/admin/stats/overview", headers={"Authorization": f"Bearer {user_token}"})
    assert r.status_code == 403
    assert r.json()["detail"]["code"] == "FORBIDDEN"


def test_overview_route(client):
    at, _ = _setup(client)
    r = client.get("/api/admin/stats/overview", headers={"Authorization": f"Bearer {at}"})
    assert r.status_code == 200
    body = r.json()
    assert body["total_apps"] == 1
    assert body["total_users"] == 2


def test_top_apps_route(client):
    at, _ = _setup(client)
    r = client.get("/api/admin/stats/top-apps?n=3", headers={"Authorization": f"Bearer {at}"})
    assert r.status_code == 200
    assert "by_downloads" in r.json() and "by_rating" in r.json()


def test_downloads_route(client):
    at, _ = _setup(client)
    r = client.get("/api/admin/stats/downloads?days=7", headers={"Authorization": f"Bearer {at}"})
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_categories_route(client):
    at, _ = _setup(client)
    r = client.get("/api/admin/stats/categories", headers={"Authorization": f"Bearer {at}"})
    assert r.status_code == 200
    assert isinstance(r.json(), list)
