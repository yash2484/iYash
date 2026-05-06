"""Auth service — Phase 2: register, authenticate, refresh tokens, OAuth account linking."""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import User
from app.schemas import UserCreate
from app.utils.security import hash_password, verify_password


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
