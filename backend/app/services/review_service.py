"""Review service — Phase 3b: user reviews and live app rating recalculation."""
import math

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import App, Review, User
from app.schemas import ReviewCreate, ReviewUpdate
from app.schemas.review import PaginatedReviews, ReviewResponse
from app.services import app_service


def _review_or_404(db: Session, review_id: int) -> Review:
    """Fetch a Review by id or raise 404 REVIEW_NOT_FOUND."""
    review = db.get(Review, review_id)
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"detail": f"No review {review_id}", "code": "REVIEW_NOT_FOUND"},
        )
    return review


def recalculate_rating(db: Session, app: App) -> None:
    """Recompute app.average_rating as the mean of its reviews (0.0 if none).

    Mutates the app in the session; the caller is responsible for committing.
    """
    avg = db.query(func.avg(Review.rating)).filter(Review.app_id == app.id).scalar()
    app.average_rating = round(float(avg), 2) if avg is not None else 0.0


def create_review(db: Session, app_slug: str, user: User, data: ReviewCreate) -> Review:
    """Create the user's review for an app they can see, then recalc rating.

    Raises:
        HTTPException 404 APP_NOT_FOUND (unknown/draft hidden from this user),
            409 REVIEW_EXISTS if the user already reviewed this app.
    """
    app = app_service.get_app(db, app_slug, user)
    existing = (
        db.query(Review)
        .filter(Review.app_id == app.id, Review.user_id == user.id)
        .first()
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"detail": "You have already reviewed this app", "code": "REVIEW_EXISTS"},
        )
    review = Review(app_id=app.id, user_id=user.id, rating=data.rating, body=data.body)
    db.add(review)
    db.flush()
    recalculate_rating(db, app)
    db.commit()
    db.refresh(review)
    return review


def list_reviews(db: Session, app_slug: str, *, page: int, limit: int, viewer: User | None) -> PaginatedReviews:
    """Return a paginated list of an app's reviews, newest first.

    Raises:
        HTTPException 404 APP_NOT_FOUND (unknown/draft hidden from viewer).
    """
    app = app_service.get_app(db, app_slug, viewer)
    base = (
        db.query(Review)
        .filter(Review.app_id == app.id)
        .order_by(Review.created_at.desc())
    )
    total = base.count()
    pages = math.ceil(total / limit) if total else 0
    rows = base.offset((page - 1) * limit).limit(limit).all()
    return PaginatedReviews(
        items=[ReviewResponse.model_validate(r) for r in rows],
        total=total,
        page=page,
        limit=limit,
        pages=pages,
    )


def update_review(db: Session, review_id: int, user: User, data: ReviewUpdate) -> Review:
    """Update the caller's own review, then recalc the app rating.

    Raises:
        HTTPException 404 REVIEW_NOT_FOUND, 403 FORBIDDEN (not the owner).
    """
    review = _review_or_404(db, review_id)
    if review.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"detail": "You can only edit your own review", "code": "FORBIDDEN"},
        )
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(review, field, value)
    db.flush()
    app = db.get(App, review.app_id)
    recalculate_rating(db, app)
    db.commit()
    db.refresh(review)
    return review


def delete_review(db: Session, review_id: int, user: User) -> None:
    """Delete a review (owner or admin), then recalc the app rating.

    Raises:
        HTTPException 404 REVIEW_NOT_FOUND, 403 FORBIDDEN (not owner and not admin).
    """
    review = _review_or_404(db, review_id)
    if review.user_id != user.id and not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"detail": "Not allowed to delete this review", "code": "FORBIDDEN"},
        )
    app_id = review.app_id
    db.delete(review)
    db.flush()
    app = db.get(App, app_id)
    recalculate_rating(db, app)
    db.commit()
