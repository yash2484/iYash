"""Stats service — Phase 3c: admin dashboard aggregate queries."""
from datetime import datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import App, Category, Download, Review, User
from app.schemas.stats import (
    CategoryBreakdownItem, DownloadsTimePoint, StatsOverview, TopApp, TopApps,
)


def overview(db: Session) -> StatsOverview:
    """Aggregate top-level catalog counts for the admin dashboard."""
    total_apps = db.query(func.count(App.id)).scalar() or 0
    published_apps = (
        db.query(func.count(App.id)).filter(App.is_published.is_(True)).scalar() or 0
    )
    total_downloads = db.query(func.count(Download.id)).scalar() or 0
    total_reviews = db.query(func.count(Review.id)).scalar() or 0
    avg = db.query(func.avg(Review.rating)).scalar()
    total_users = db.query(func.count(User.id)).scalar() or 0
    return StatsOverview(
        total_apps=total_apps,
        published_apps=published_apps,
        total_downloads=total_downloads,
        total_reviews=total_reviews,
        average_rating=round(float(avg), 2) if avg is not None else 0.0,
        total_users=total_users,
    )


def top_apps(db: Session, n: int = 5) -> TopApps:
    """Return the top N apps by download count and by average rating.

    Admin-only dashboard view: intentionally includes unpublished/draft apps
    (no is_published filter) so the owner sees the full catalog.
    """
    by_downloads = (
        db.query(App).order_by(App.download_count.desc(), App.id.asc()).limit(n).all()
    )
    by_rating = (
        db.query(App).order_by(App.average_rating.desc(), App.id.asc()).limit(n).all()
    )
    return TopApps(
        by_downloads=[TopApp.model_validate(a) for a in by_downloads],
        by_rating=[TopApp.model_validate(a) for a in by_rating],
    )


def downloads_by_day(db: Session, days: int = 30) -> list[DownloadsTimePoint]:
    """Download counts grouped by calendar day over the last `days` days."""
    since = datetime.utcnow() - timedelta(days=days)
    rows = (
        db.query(func.date(Download.downloaded_at).label("day"), func.count(Download.id))
        .filter(Download.downloaded_at >= since)
        .group_by("day")
        .order_by("day")
        .all()
    )
    return [DownloadsTimePoint(date=str(day), count=count) for day, count in rows]


def category_breakdown(db: Session) -> list[CategoryBreakdownItem]:
    """App and download counts per category, ordered by category name."""
    rows = (
        db.query(
            Category.name,
            func.count(App.id),
            func.coalesce(func.sum(App.download_count), 0),
        )
        .outerjoin(App, App.category_id == Category.id)
        .group_by(Category.id)
        .order_by(Category.name.asc())
        .all()
    )
    return [
        CategoryBreakdownItem(category=name, app_count=app_count, download_count=int(dl))
        for name, app_count, dl in rows
    ]
