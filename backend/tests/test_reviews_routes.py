def _setup(client):
    admin = client.post("/api/auth/register", json={
        "username": "admin", "email": "a@e.com", "password": "test1234"}).json()
    bob = client.post("/api/auth/register", json={
        "username": "bob", "email": "b@e.com", "password": "test1234"}).json()
    at = admin["access_token"]
    slug = client.post("/api/admin/apps", headers={"Authorization": f"Bearer {at}"},
                       json={"name": "Game"}).json()["slug"]
    client.patch(f"/api/admin/apps/{slug}", headers={"Authorization": f"Bearer {at}"},
                 json={"is_published": True})
    return at, bob["access_token"], slug


def test_post_review_requires_auth(client):
    _, _, slug = _setup(client)
    r = client.post(f"/api/reviews/{slug}", json={"rating": 5})
    assert r.status_code == 401


def test_post_and_list_reviews(client):
    _, bob, slug = _setup(client)
    pr = client.post(f"/api/reviews/{slug}", headers={"Authorization": f"Bearer {bob}"},
                     json={"rating": 4, "body": "nice"})
    assert pr.status_code == 201
    lr = client.get(f"/api/reviews/{slug}")
    assert lr.status_code == 200
    body = lr.json()
    assert body["total"] == 1
    assert body["items"][0]["rating"] == 4
    assert body["items"][0]["user"]["username"] == "bob"


def test_duplicate_review_409(client):
    _, bob, slug = _setup(client)
    client.post(f"/api/reviews/{slug}", headers={"Authorization": f"Bearer {bob}"}, json={"rating": 4})
    r = client.post(f"/api/reviews/{slug}", headers={"Authorization": f"Bearer {bob}"}, json={"rating": 2})
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "REVIEW_EXISTS"


def test_patch_own_review_and_app_rating_updates(client):
    at, bob, slug = _setup(client)
    rid = client.post(f"/api/reviews/{slug}", headers={"Authorization": f"Bearer {bob}"},
                      json={"rating": 2}).json()["id"]
    pr = client.patch(f"/api/reviews/{rid}", headers={"Authorization": f"Bearer {bob}"},
                      json={"rating": 5})
    assert pr.status_code == 200
    assert pr.json()["rating"] == 5
    detail = client.get(f"/api/apps/{slug}").json()
    assert detail["average_rating"] == 5.0


def test_delete_review_204(client):
    _, bob, slug = _setup(client)
    rid = client.post(f"/api/reviews/{slug}", headers={"Authorization": f"Bearer {bob}"},
                      json={"rating": 3}).json()["id"]
    dr = client.delete(f"/api/reviews/{rid}", headers={"Authorization": f"Bearer {bob}"})
    assert dr.status_code == 204
    assert client.get(f"/api/reviews/{slug}").json()["total"] == 0
