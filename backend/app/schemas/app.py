from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from app.schemas.category import CategoryResponse
from app.schemas.app_version import AppVersionResponse
from app.schemas.screenshot import ScreenshotResponse


class AppBase(BaseModel):
    name: str
    tagline: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[int] = None
    icon_url: Optional[str] = None
    install_instructions: Optional[dict] = None


class AppCreate(AppBase):
    pass


class AppUpdate(BaseModel):
    name: Optional[str] = None
    tagline: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[int] = None
    icon_url: Optional[str] = None
    is_published: Optional[bool] = None
    is_featured: Optional[bool] = None
    install_instructions: Optional[dict] = None


class AppResponse(AppBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    is_published: bool
    is_featured: bool
    average_rating: float
    download_count: int
    created_by: int
    created_at: datetime
    updated_at: datetime
    category: Optional[CategoryResponse] = None
    versions: list[AppVersionResponse] = []
    screenshots: list[ScreenshotResponse] = []


class AppListItem(BaseModel):
    """Lightweight app row for list/search responses (no nested versions/screenshots)."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    name: str
    tagline: Optional[str] = None
    icon_url: Optional[str] = None
    average_rating: float
    download_count: int
    is_featured: bool
    is_published: bool
    # updated_at intentionally omitted — lightweight list item; add if a recency-sorted list needs it
    created_at: datetime
    category: Optional[CategoryResponse] = None


class PaginatedApps(BaseModel):
    items: list[AppListItem]
    total: int
    page: int
    limit: int
    pages: int
