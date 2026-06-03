"""Stats DTOs — Phase 3c admin dashboard responses."""
from pydantic import BaseModel, ConfigDict


class StatsOverview(BaseModel):
    total_apps: int
    published_apps: int
    total_downloads: int
    total_reviews: int
    average_rating: float
    total_users: int


class TopApp(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str
    download_count: int
    average_rating: float


class TopApps(BaseModel):
    by_downloads: list[TopApp]
    by_rating: list[TopApp]


class DownloadsTimePoint(BaseModel):
    date: str
    count: int


class CategoryBreakdownItem(BaseModel):
    category: str
    app_count: int
    download_count: int
