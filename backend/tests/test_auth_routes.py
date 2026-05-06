def _register(client, username="yash", email="yash@example.com", password="test1234"):
    return client.post(
        "/api/auth/register",
        json={"username": username, "email": email, "password": password},
    )


def test_register_returns_token_pair_and_user(client):
    r = _register(client)
    assert r.status_code == 201
    body = r.json()
    assert "access_token" in body
    assert "refresh_token" in body
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "yash@example.com"
    assert body["user"]["is_admin"] is True


def test_register_short_password_returns_422(client):
    r = client.post(
        "/api/auth/register",
        json={"username": "x", "email": "x@example.com", "password": "short"},
    )
    assert r.status_code == 422


def test_register_duplicate_email_returns_409(client):
    _register(client)
    r = _register(client, username="other")
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "EMAIL_TAKEN"


def test_login_happy_path_returns_token_pair(client):
    _register(client)
    r = client.post(
        "/api/auth/login",
        json={"email": "yash@example.com", "password": "test1234"},
    )
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_login_wrong_password_returns_401(client):
    _register(client)
    r = client.post(
        "/api/auth/login",
        json={"email": "yash@example.com", "password": "WRONG_PASSWORD"},
    )
    assert r.status_code == 401
    assert r.json()["detail"]["code"] == "INVALID_CREDENTIALS"


def test_refresh_returns_new_pair(client):
    reg = _register(client).json()
    r = client.post(
        "/api/auth/refresh",
        json={"refresh_token": reg["refresh_token"]},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["access_token"] != reg["access_token"]


def test_refresh_with_access_token_returns_401(client):
    reg = _register(client).json()
    r = client.post(
        "/api/auth/refresh",
        json={"refresh_token": reg["access_token"]},
    )
    assert r.status_code == 401
    assert r.json()["detail"]["code"] == "INVALID_TOKEN_TYPE"


def test_logout_returns_204(client):
    r = client.post("/api/auth/logout")
    assert r.status_code == 204


def test_me_with_valid_token_returns_user(client):
    reg = _register(client).json()
    token = reg["access_token"]
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == "yash@example.com"


def test_me_without_token_returns_401(client):
    r = client.get("/api/auth/me")
    assert r.status_code == 401


def test_login_rate_limit_triggers_429(client):
    _register(client)
    # Re-enable limiter for this test only (fixture disabled it)
    from app.main import app
    app.state.limiter.enabled = True
    app.state.limiter.reset()
    try:
        last_status = None
        for _ in range(7):
            r = client.post(
                "/api/auth/login",
                json={"email": "yash@example.com", "password": "test1234"},
            )
            last_status = r.status_code
        assert last_status == 429
    finally:
        app.state.limiter.enabled = False
        app.state.limiter.reset()
