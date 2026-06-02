"""Tests for QR code util and GET /api/apps/{slug}/qr route."""


def test_build_qr_png_returns_png_bytes():
    from app.utils.qrcode_util import build_qr_png
    data = build_qr_png("http://localhost/apps/demo")
    assert isinstance(data, bytes)
    assert data[:8] == b"\x89PNG\r\n\x1a\n"   # PNG signature


def _admin_and_app(client):
    admin = client.post("/api/auth/register", json={
        "username": "admin", "email": "a@e.com", "password": "test1234"}).json()
    at = admin["access_token"]
    slug = client.post("/api/admin/apps", headers={"Authorization": f"Bearer {at}"},
                       json={"name": "Demo"}).json()["slug"]
    client.patch(f"/api/admin/apps/{slug}", headers={"Authorization": f"Bearer {at}"},
                 json={"is_published": True})
    return slug


def test_qr_route_returns_png(client):
    slug = _admin_and_app(client)
    r = client.get(f"/api/apps/{slug}/qr")
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    assert r.content[:8] == b"\x89PNG\r\n\x1a\n"
