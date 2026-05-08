from typing import Literal, Optional
from pydantic import BaseModel, EmailStr
from app.schemas.user import UserResponse


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse


class OAuthUserInfo(BaseModel):
    provider: Literal["google", "github"]
    oauth_id: str
    email: EmailStr
    username: str
    avatar_url: Optional[str] = None
