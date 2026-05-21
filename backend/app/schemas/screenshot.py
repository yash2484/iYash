from typing import Optional
from pydantic import BaseModel, ConfigDict


class ScreenshotBase(BaseModel):
    file_path: str
    caption: Optional[str] = None
    sort_order: int = 0


class ScreenshotCreate(ScreenshotBase):
    app_id: int


class ScreenshotUpdate(BaseModel):
    caption: Optional[str] = None
    sort_order: Optional[int] = None


class ScreenshotResponse(ScreenshotBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    app_id: int


class ScreenshotReorder(BaseModel):
    ordered_ids: list[int]
