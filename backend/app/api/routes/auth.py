"""Auth routes — register, login, refresh, logout, me, OAuth (Phase 2)."""
from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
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
