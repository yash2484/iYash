from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field
from app.schemas.user import UserResponse


class ReviewBase(BaseModel):
    rating: int = Field(ge=1, le=5)
    body: Optional[str] = None


class ReviewCreate(ReviewBase):
    pass


class ReviewUpdate(BaseModel):
    rating: Optional[int] = Field(None, ge=1, le=5)
    body: Optional[str] = None


class ReviewResponse(ReviewBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    app_id: int
    user_id: int
    created_at: datetime
    user: Optional[UserResponse] = None


class PaginatedReviews(BaseModel):
    items: list[ReviewResponse]
    total: int
    page: int
    limit: int
    pages: int
