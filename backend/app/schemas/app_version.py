from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class AppVersionBase(BaseModel):
    version_string: str
    changelog: Optional[str] = None
    platform: Optional[str] = None


class AppVersionCreate(AppVersionBase):
    pass


class AppVersionUpdate(BaseModel):
    changelog: Optional[str] = None


class AppVersionResponse(AppVersionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    app_id: int
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    sha256_hash: Optional[str] = None
    download_count: int
    created_at: datetime
