"""
Security utilities for iYash: password hashing and JWT token management.
"""
from datetime import datetime, timedelta

from fastapi import HTTPException, status
from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import get_settings

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain: str) -> str:
    """Hash a plain-text password using bcrypt.

    Args:
        plain: The raw password string to hash.

    Returns:
        A bcrypt hash string starting with '$2b$'.
    """
    return _pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a plain-text password against a stored bcrypt hash.

    Args:
        plain: The raw password to check.
        hashed: The stored bcrypt hash.

    Returns:
        True if the password matches, False otherwise.
    """
    return _pwd_context.verify(plain, hashed)


def create_access_token(data: dict) -> str:
    """Create a short-lived JWT access token.

    Args:
        data: Claims to embed in the token (e.g. {"sub": user_id}).

    Returns:
        A signed JWT string with type='access' and an expiry claim.
    """
    settings = get_settings()
    payload = data.copy()
    payload.update(
        {
            "exp": datetime.utcnow() + timedelta(minutes=settings.JWT_ACCESS_EXPIRE_MINUTES),
            "type": "access",
        }
    )
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")


def create_refresh_token(data: dict) -> str:
    """Create a long-lived JWT refresh token.

    Args:
        data: Claims to embed in the token (e.g. {"sub": user_id}).

    Returns:
        A signed JWT string with type='refresh' and a longer expiry claim.
    """
    settings = get_settings()
    payload = data.copy()
    payload.update(
        {
            "exp": datetime.utcnow() + timedelta(days=settings.JWT_REFRESH_EXPIRE_DAYS),
            "type": "refresh",
        }
    )
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")


def decode_token(token: str) -> dict:
    """Decode and validate a JWT token.

    Args:
        token: The JWT string to decode.

    Returns:
        The decoded payload as a dictionary.

    Raises:
        HTTPException: 401 UNAUTHORIZED if the token is invalid or expired.
    """
    settings = get_settings()
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"detail": "Invalid or expired token", "code": "INVALID_TOKEN"},
        )
