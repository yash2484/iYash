"""Review routes — Phase 3b."""
from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_current_user_optional
from app.database import get_db
from app.models import User
from app.schemas import PaginatedReviews, ReviewCreate, ReviewResponse, ReviewUpdate
from app.services import review_service

router = APIRouter()


@router.get("/{app_slug}", response_model=PaginatedReviews)
async def list_reviews(
    app_slug: str,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    return review_service.list_reviews(db, app_slug, page=page, limit=limit, viewer=viewer)


@router.post("/{app_slug}", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def create_review(
    app_slug: str,
    data: ReviewCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return review_service.create_review(db, app_slug, user, data)


@router.patch("/{review_id}", response_model=ReviewResponse)
async def update_review(
    review_id: int,
    data: ReviewUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return review_service.update_review(db, review_id, user, data)


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_review(
    review_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    review_service.delete_review(db, review_id, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
