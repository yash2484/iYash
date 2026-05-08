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


import respx
import httpx


def test_google_login_returns_503_when_unconfigured(client, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "")
    from app.config import get_settings
    get_settings.cache_clear()
    r = client.get("/api/auth/google/login", follow_redirects=False)
    assert r.status_code == 503
    assert r.json()["detail"]["code"] == "OAUTH_NOT_CONFIGURED"
    get_settings.cache_clear()


def test_google_login_redirects_to_provider_when_configured(client, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "fake-cid")
    monkeypatch.setenv("GOOGLE_REDIRECT_URI", "http://localhost/cb")
    from app.config import get_settings
    get_settings.cache_clear()
    r = client.get("/api/auth/google/login", follow_redirects=False)
    assert r.status_code in (302, 307)
    assert "accounts.google.com" in r.headers["location"]
    assert "state=" in r.headers["location"]
    set_cookie = r.headers.get("set-cookie", "")
    assert "oauth_state" in set_cookie or "oauth_state" in r.cookies
    get_settings.cache_clear()


def test_github_login_redirects_to_provider_when_configured(client, monkeypatch):
    monkeypatch.setenv("GITHUB_CLIENT_ID", "fake-gh-cid")
    monkeypatch.setenv("GITHUB_REDIRECT_URI", "http://localhost/cb")
    from app.config import get_settings
    get_settings.cache_clear()
    r = client.get("/api/auth/github/login", follow_redirects=False)
    assert r.status_code in (302, 307)
    assert "github.com/login/oauth/authorize" in r.headers["location"]
    get_settings.cache_clear()


@respx.mock
def test_google_callback_creates_user_and_returns_token_pair(client, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "fake-cid")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "fake-csecret")
    monkeypatch.setenv("GOOGLE_REDIRECT_URI", "http://localhost/cb")
    from app.config import get_settings
    get_settings.cache_clear()

    respx.post("https://oauth2.googleapis.com/token").mock(
        return_value=httpx.Response(200, json={"access_token": "ya29.fake"})
    )
    respx.get("https://openidconnect.googleapis.com/v1/userinfo").mock(
        return_value=httpx.Response(200, json={
            "sub": "g-1", "email": "oauth@example.com",
            "name": "Test User", "picture": None,
        })
    )

    client.cookies.set("oauth_state", "test-state")
    r = client.get(
        "/api/auth/google/callback",
        params={"code": "fake-code", "state": "test-state"},
    )
    assert r.status_code == 200
    body = r.json()
    assert "access_token" in body
    assert body["user"]["email"] == "oauth@example.com"
    get_settings.cache_clear()


def test_oauth_callback_state_mismatch_returns_400(client, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "fake-cid")
    from app.config import get_settings
    get_settings.cache_clear()
    client.cookies.set("oauth_state", "right")
    r = client.get(
        "/api/auth/google/callback",
        params={"code": "x", "state": "wrong"},
    )
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "OAUTH_STATE_MISMATCH"
    get_settings.cache_clear()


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
