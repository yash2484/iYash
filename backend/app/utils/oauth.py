"""OAuth utilities — Google and GitHub provider integration (Phase 2)."""
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException, status

from app.config import get_settings
from app.schemas import OAuthUserInfo


GOOGLE_AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"

GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_USER_URL = "https://api.github.com/user"
GITHUB_EMAILS_URL = "https://api.github.com/user/emails"


def _exchange_failed(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail={"detail": detail, "code": "OAUTH_EXCHANGE_FAILED"},
    )


def build_google_authorize_url(state: str) -> str:
    s = get_settings()
    params = {
        "client_id": s.GOOGLE_CLIENT_ID,
        "redirect_uri": s.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "access_type": "offline",
        "prompt": "consent",
    }
    return f"{GOOGLE_AUTHORIZE_URL}?{urlencode(params)}"


def build_github_authorize_url(state: str) -> str:
    s = get_settings()
    params = {
        "client_id": s.GITHUB_CLIENT_ID,
        "redirect_uri": s.GITHUB_REDIRECT_URI,
        "scope": "read:user user:email",
        "state": state,
    }
    return f"{GITHUB_AUTHORIZE_URL}?{urlencode(params)}"


async def exchange_google_code(code: str) -> OAuthUserInfo:
    s = get_settings()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            token_resp = await client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "code": code,
                    "client_id": s.GOOGLE_CLIENT_ID,
                    "client_secret": s.GOOGLE_CLIENT_SECRET,
                    "redirect_uri": s.GOOGLE_REDIRECT_URI,
                    "grant_type": "authorization_code",
                },
            )
            if token_resp.status_code != 200:
                raise _exchange_failed(f"Google token endpoint returned {token_resp.status_code}")
            access = token_resp.json().get("access_token")
            if not access:
                raise _exchange_failed("Google token response missing access_token")

            user_resp = await client.get(
                GOOGLE_USERINFO_URL,
                headers={"Authorization": f"Bearer {access}"},
            )
            if user_resp.status_code != 200:
                raise _exchange_failed(f"Google userinfo returned {user_resp.status_code}")
            data = user_resp.json()
    except HTTPException:
        raise
    except Exception as e:
        raise _exchange_failed(f"Google OAuth call failed: {e}")

    email = data.get("email")
    if not email:
        raise _exchange_failed("Google userinfo missing email")
    return OAuthUserInfo(
        provider="google",
        oauth_id=data["sub"],
        email=email,
        username=data.get("name") or email.split("@")[0],
        avatar_url=data.get("picture"),
    )


async def exchange_github_code(code: str) -> OAuthUserInfo:
    s = get_settings()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            token_resp = await client.post(
                GITHUB_TOKEN_URL,
                headers={"Accept": "application/json"},
                data={
                    "code": code,
                    "client_id": s.GITHUB_CLIENT_ID,
                    "client_secret": s.GITHUB_CLIENT_SECRET,
                    "redirect_uri": s.GITHUB_REDIRECT_URI,
                },
            )
            if token_resp.status_code != 200:
                raise _exchange_failed(f"GitHub token endpoint returned {token_resp.status_code}")
            access = token_resp.json().get("access_token")
            if not access:
                raise _exchange_failed("GitHub token response missing access_token")

            headers = {"Authorization": f"Bearer {access}", "Accept": "application/vnd.github+json"}
            user_resp = await client.get(GITHUB_USER_URL, headers=headers)
            if user_resp.status_code != 200:
                raise _exchange_failed(f"GitHub user endpoint returned {user_resp.status_code}")
            user = user_resp.json()

            emails_resp = await client.get(GITHUB_EMAILS_URL, headers=headers)
            if emails_resp.status_code != 200:
                raise _exchange_failed(f"GitHub emails endpoint returned {emails_resp.status_code}")
            emails = emails_resp.json()
    except HTTPException:
        raise
    except Exception as e:
        raise _exchange_failed(f"GitHub OAuth call failed: {e}")

    primary = next((e for e in emails if e.get("primary") and e.get("verified")), None)
    if not primary:
        raise _exchange_failed("No verified primary email on GitHub account")

    return OAuthUserInfo(
        provider="github",
        oauth_id=str(user["id"]),
        email=primary["email"],
        username=user["login"],
        avatar_url=user.get("avatar_url"),
    )
