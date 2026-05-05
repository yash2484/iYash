from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class DownloadCreate(BaseModel):
    app_id: int
    version_id: Optional[int] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None


class DownloadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    app_id: int
    version_id: Optional[int] = None
    user_id: Optional[int] = None
    downloaded_at: datetime
