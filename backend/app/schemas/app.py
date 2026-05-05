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
