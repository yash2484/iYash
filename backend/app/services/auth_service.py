"""Auth service — Phase 2: register, authenticate, refresh tokens, OAuth account linking."""
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import User
from app.schemas import UserCreate
from app.schemas import TokenPair, UserResponse
from app.utils.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)


def register_user(db: Session, data: UserCreate) -> User:
    """Create a new local-auth user. First user becomes admin.

    Raises:
        HTTPException 409 EMAIL_TAKEN / USERNAME_TAKEN on conflict.
    """
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"detail": "Email already registered", "code": "EMAIL_TAKEN"},
        )
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"detail": "Username already taken", "code": "USERNAME_TAKEN"},
        )

    is_first_user = db.query(User).count() == 0
    user = User(
        username=data.username,
        email=data.email,
        hashed_password=hash_password(data.password),
        is_admin=is_first_user,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User:
    """Look up a user by email and verify their password.

    Raises:
        HTTPException 401 INVALID_CREDENTIALS for wrong email or password
            (single error code prevents user enumeration).
        HTTPException 401 USE_OAUTH_LOGIN if user has no local password.
    """
    user = db.query(User).filter(User.email == email).first()
    invalid = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"detail": "Invalid email or password", "code": "INVALID_CREDENTIALS"},
    )
    if not user:
        raise invalid
    if user.hashed_password is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "detail": "This account uses OAuth login. Sign in with your provider.",
                "code": "USE_OAUTH_LOGIN",
            },
        )
    if not verify_password(password, user.hashed_password):
        raise invalid
    return user


def create_token_pair(user: User) -> TokenPair:
    """Issue a fresh access + refresh token pair for the given user.

    Adds a unique jti (JWT ID) to each token so rotated pairs are guaranteed
    to differ from their predecessors even when issued in the same second.
    """
    access = create_access_token({"sub": str(user.id), "jti": uuid.uuid4().hex})
    refresh = create_refresh_token({"sub": str(user.id), "jti": uuid.uuid4().hex})
    return TokenPair(
        access_token=access,
        refresh_token=refresh,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


def refresh_token_pair(db: Session, refresh_token: str) -> TokenPair:
    """Validate a refresh token and rotate to a fresh pair.

    Raises:
        HTTPException 401 INVALID_TOKEN (from decode_token), INVALID_TOKEN_TYPE,
            or USER_NOT_FOUND.
    """
    payload = decode_token(refresh_token)
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"detail": "Wrong token type", "code": "INVALID_TOKEN_TYPE"},
        )
    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == int(user_id)).first() if user_id else None
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"detail": "User not found", "code": "USER_NOT_FOUND"},
        )
    return create_token_pair(user)


def get_or_create_oauth_user(db: Session, info) -> User:
    """Look up or create a user from an OAuth provider's userinfo.

    Resolution order:
      1. Existing user with matching (provider, oauth_id) — return as-is.
      2. Existing local user with matching email and no oauth_provider — link.
      3. Otherwise — create a fresh user. First overall user becomes admin.

    `info` is an OAuthUserInfo schema (typed in callers).
    """
    existing = (
        db.query(User)
        .filter(User.oauth_provider == info.provider, User.oauth_id == info.oauth_id)
        .first()
    )
    if existing:
        return existing

    by_email = db.query(User).filter(User.email == info.email).first()
    if by_email and by_email.oauth_provider is None:
        by_email.oauth_provider = info.provider
        by_email.oauth_id = info.oauth_id
        if info.avatar_url and not by_email.avatar_url:
            by_email.avatar_url = info.avatar_url
        db.commit()
        db.refresh(by_email)
        return by_email

    username = info.username
    suffix = 2
    while db.query(User).filter(User.username == username).first():
        username = f"{info.username}_{suffix}"
        suffix += 1

    is_first_user = db.query(User).count() == 0
    user = User(
        username=username,
        email=info.email,
        hashed_password=None,
        oauth_provider=info.provider,
        oauth_id=info.oauth_id,
        avatar_url=info.avatar_url,
        is_admin=is_first_user,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
