from app.schemas.user import UserCreate, UserUpdate, UserResponse
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryResponse
from app.schemas.app_version import AppVersionCreate, AppVersionUpdate, AppVersionResponse
from app.schemas.screenshot import ScreenshotCreate, ScreenshotUpdate, ScreenshotResponse
from app.schemas.app import AppCreate, AppUpdate, AppResponse
from app.schemas.review import ReviewCreate, ReviewUpdate, ReviewResponse
from app.schemas.download import DownloadCreate, DownloadResponse

__all__ = [
    "UserCreate", "UserUpdate", "UserResponse",
    "CategoryCreate", "CategoryUpdate", "CategoryResponse",
    "AppVersionCreate", "AppVersionUpdate", "AppVersionResponse",
    "ScreenshotCreate", "ScreenshotUpdate", "ScreenshotResponse",
    "AppCreate", "AppUpdate", "AppResponse",
    "ReviewCreate", "ReviewUpdate", "ReviewResponse",
    "DownloadCreate", "DownloadResponse",
]

from app.schemas.auth import LoginRequest, RefreshRequest, TokenPair, OAuthUserInfo

__all__ += ["LoginRequest", "RefreshRequest", "TokenPair", "OAuthUserInfo"]

from app.schemas.app import AppListItem, PaginatedApps
from app.schemas.category import CategoryWithCount

__all__ += ["AppListItem", "PaginatedApps", "CategoryWithCount"]

from app.schemas.review import PaginatedReviews
from app.schemas.screenshot import ScreenshotReorder

__all__ += ["PaginatedReviews", "ScreenshotReorder"]

from app.schemas.stats import (
    StatsOverview, TopApp, TopApps, DownloadsTimePoint, CategoryBreakdownItem,
)

__all__ += ["StatsOverview", "TopApp", "TopApps", "DownloadsTimePoint", "CategoryBreakdownItem"]
