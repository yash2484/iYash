import pytest
import httpx
import respx
from fastapi import HTTPException
from app.utils import oauth


def test_build_google_authorize_url_includes_state_and_client_id(monkeypatch):
    monkeypatch.setattr(
        "app.utils.oauth.get_settings",
        lambda: type("S", (), {
            "GOOGLE_CLIENT_ID": "fake-google-client",
            "GOOGLE_REDIRECT_URI": "http://localhost/api/auth/google/callback",
        })(),
    )
    url = oauth.build_google_authorize_url(state="random-state-123")
    assert "client_id=fake-google-client" in url
    assert "state=random-state-123" in url
    assert "scope=openid+email+profile" in url or "scope=openid%20email%20profile" in url


def test_build_github_authorize_url_includes_state(monkeypatch):
    monkeypatch.setattr(
        "app.utils.oauth.get_settings",
        lambda: type("S", (), {
            "GITHUB_CLIENT_ID": "fake-github-client",
            "GITHUB_REDIRECT_URI": "http://localhost/api/auth/github/callback",
        })(),
    )
    url = oauth.build_github_authorize_url(state="abc")
    assert "client_id=fake-github-client" in url
    assert "state=abc" in url


@pytest.mark.asyncio
@respx.mock
async def test_exchange_google_code_returns_oauth_user_info(monkeypatch):
    monkeypatch.setattr(
        "app.utils.oauth.get_settings",
        lambda: type("S", (), {
            "GOOGLE_CLIENT_ID": "cid",
            "GOOGLE_CLIENT_SECRET": "csecret",
            "GOOGLE_REDIRECT_URI": "http://localhost/cb",
        })(),
    )
    respx.post("https://oauth2.googleapis.com/token").mock(
        return_value=httpx.Response(200, json={"access_token": "ya29.fake"})
    )
    respx.get("https://openidconnect.googleapis.com/v1/userinfo").mock(
        return_value=httpx.Response(200, json={
            "sub": "google-id-1", "email": "u@example.com",
            "name": "Real Name", "picture": "http://img/x.png",
        })
    )
    info = await oauth.exchange_google_code("fake-code")
    assert info.provider == "google"
    assert info.oauth_id == "google-id-1"
    assert info.email == "u@example.com"
    assert info.avatar_url == "http://img/x.png"


@pytest.mark.asyncio
@respx.mock
async def test_exchange_google_code_token_failure_raises_502(monkeypatch):
    monkeypatch.setattr(
        "app.utils.oauth.get_settings",
        lambda: type("S", (), {
            "GOOGLE_CLIENT_ID": "cid",
            "GOOGLE_CLIENT_SECRET": "csecret",
            "GOOGLE_REDIRECT_URI": "http://localhost/cb",
        })(),
    )
    respx.post("https://oauth2.googleapis.com/token").mock(
        return_value=httpx.Response(400, json={"error": "bad_code"})
    )
    with pytest.raises(HTTPException) as exc:
        await oauth.exchange_google_code("bad")
    assert exc.value.status_code == 502
    assert exc.value.detail["code"] == "OAUTH_EXCHANGE_FAILED"


@pytest.mark.asyncio
@respx.mock
async def test_exchange_github_code_returns_oauth_user_info(monkeypatch):
    monkeypatch.setattr(
        "app.utils.oauth.get_settings",
        lambda: type("S", (), {
            "GITHUB_CLIENT_ID": "cid",
            "GITHUB_CLIENT_SECRET": "csecret",
            "GITHUB_REDIRECT_URI": "http://localhost/cb",
        })(),
    )
    respx.post("https://github.com/login/oauth/access_token").mock(
        return_value=httpx.Response(200, json={"access_token": "gho_fake"})
    )
    respx.get("https://api.github.com/user").mock(
        return_value=httpx.Response(200, json={
            "id": 99, "login": "octocat", "name": "Octo Cat",
            "avatar_url": "http://gh/img.png",
        })
    )
    respx.get("https://api.github.com/user/emails").mock(
        return_value=httpx.Response(200, json=[
            {"email": "octo@example.com", "primary": True, "verified": True},
            {"email": "alt@example.com", "primary": False, "verified": True},
        ])
    )
    info = await oauth.exchange_github_code("fake-code")
    assert info.provider == "github"
    assert info.oauth_id == "99"
    assert info.email == "octo@example.com"
    assert info.username == "octocat"
    assert info.avatar_url == "http://gh/img.png"
