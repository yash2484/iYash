"""Auth routes — register, login, refresh, logout, me, OAuth (Phase 2)."""
import secrets
from typing import Optional

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.config import get_settings
from app.database import get_db
from app.middleware.rate_limiter import limiter
from app.models import User
from app.schemas import (
    LoginRequest,
    RefreshRequest,
    TokenPair,
    UserCreate,
    UserResponse,
)
from app.services import auth_service
from app.utils import oauth as oauth_utils

router = APIRouter()


@router.post("/register", response_model=TokenPair, status_code=status.HTTP_201_CREATED)
@limiter.limit("3/minute")
async def register(request: Request, data: UserCreate, db: Session = Depends(get_db)):
    user = auth_service.register_user(db, data)
    return auth_service.create_token_pair(user)


@router.post("/login", response_model=TokenPair)
@limiter.limit("5/minute")
async def login(request: Request, data: LoginRequest, db: Session = Depends(get_db)):
    user = auth_service.authenticate_user(db, data.email, data.password)
    return auth_service.create_token_pair(user)


@router.post("/refresh", response_model=TokenPair)
async def refresh(data: RefreshRequest, db: Session = Depends(get_db)):
    return auth_service.refresh_token_pair(db, data.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout():
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserResponse)
async def me(current_user: User = Depends(get_current_user)):
    return current_user


def _check_oauth_configured(provider: str):
    """Block OAuth flows when CLIENT_ID is still the placeholder empty string.

    See docs/EXTERNAL_SERVICES.md §1 (Google) / §2 (GitHub) for setup steps.
    """
    s = get_settings()
    cid = s.GOOGLE_CLIENT_ID if provider == "google" else s.GITHUB_CLIENT_ID
    if not cid:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "detail": f"{provider.title()} OAuth is not configured",
                "code": "OAUTH_NOT_CONFIGURED",
            },
        )


def _verify_state(state: str, oauth_state_cookie: Optional[str]):
    if not oauth_state_cookie or oauth_state_cookie != state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"detail": "OAuth state mismatch", "code": "OAUTH_STATE_MISMATCH"},
        )


@router.get("/google/login")
async def google_login():
    _check_oauth_configured("google")
    state = secrets.token_hex(16)
    url = oauth_utils.build_google_authorize_url(state)
    response = RedirectResponse(url, status_code=status.HTTP_302_FOUND)
    response.set_cookie("oauth_state", state, max_age=300, httponly=True, samesite="lax")
    return response


@router.get("/github/login")
async def github_login():
    _check_oauth_configured("github")
    state = secrets.token_hex(16)
    url = oauth_utils.build_github_authorize_url(state)
    response = RedirectResponse(url, status_code=status.HTTP_302_FOUND)
    response.set_cookie("oauth_state", state, max_age=300, httponly=True, samesite="lax")
    return response


@router.get("/google/callback", response_model=TokenPair)
async def google_callback(
    code: str,
    state: str,
    oauth_state: Optional[str] = Cookie(default=None),
    db: Session = Depends(get_db),
):
    _verify_state(state, oauth_state)
    info = await oauth_utils.exchange_google_code(code)
    user = auth_service.get_or_create_oauth_user(db, info)
    return auth_service.create_token_pair(user)


@router.get("/github/callback", response_model=TokenPair)
async def github_callback(
    code: str,
    state: str,
    oauth_state: Optional[str] = Cookie(default=None),
    db: Session = Depends(get_db),
):
    _verify_state(state, oauth_state)
    info = await oauth_utils.exchange_github_code(code)
    user = auth_service.get_or_create_oauth_user(db, info)
    return auth_service.create_token_pair(user)
