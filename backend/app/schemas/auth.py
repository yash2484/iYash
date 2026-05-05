from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr
from app.schemas.user import UserResponse


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse


class OAuthUserInfo(BaseModel):
    provider: str
    oauth_id: str
    email: EmailStr
    username: str
    avatar_url: Optional[str] = None
