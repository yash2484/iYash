def test_stats_schemas_importable():
    from app.schemas import (
        StatsOverview, TopApp, TopApps, DownloadsTimePoint, CategoryBreakdownItem,
    )
    o = StatsOverview(total_apps=1, published_apps=1, total_downloads=0,
                      total_reviews=0, average_rating=0.0, total_users=1)
    assert o.total_apps == 1


from datetime import datetime, timedelta

import pytest
from app.services import stats_service, app_service, review_service
from app.schemas import AppCreate, ReviewCreate
from app.models import User, Category, App, Download, AppVersion


def _admin(db):
    u = User(username="admin", email="a@e.com", hashed_password="x", is_admin=True)
    db.add(u); db.commit(); db.refresh(u)
    return u


def _user(db, name):
    u = User(username=name, email=f"{name}@e.com", hashed_password="x")
    db.add(u); db.commit(); db.refresh(u)
    return u


def _published_app(db, admin, name, *, downloads=0, category=None):
    app = app_service.create_app(db, AppCreate(name=name, category_id=category), admin.id)
    app.is_published = True
    app.download_count = downloads
    db.commit()
    return app


def test_overview_counts(db_session):
    admin = _admin(db_session)
    a = _published_app(db_session, admin, "Alpha", downloads=3)
    _published_app(db_session, admin, "Beta")  # published, 0 downloads
    draft = app_service.create_app(db_session, AppCreate(name="Draft"), admin.id)  # unpublished
    u = _user(db_session, "rev")
    review_service.create_review(db_session, a.slug, u, ReviewCreate(rating=4))
    db_session.add(Download(app_id=a.id))
    db_session.add(Download(app_id=a.id))
    db_session.commit()
    o = stats_service.overview(db_session)
    assert o.total_apps == 3
    assert o.published_apps == 2
    assert o.total_downloads == 2          # counts Download rows
    assert o.total_reviews == 1
    assert o.average_rating == 4.0
    assert o.total_users == 2              # admin + rev


def test_top_apps_orders_by_downloads_and_rating(db_session):
    admin = _admin(db_session)
    low = _published_app(db_session, admin, "Low", downloads=1)
    high = _published_app(db_session, admin, "High", downloads=99)
    high.average_rating = 4.9
    low.average_rating = 1.0
    db_session.commit()
    top = stats_service.top_apps(db_session, n=2)
    assert top.by_downloads[0].slug == "high"
    assert top.by_rating[0].slug == "high"


def test_top_apps_includes_unpublished(db_session):
    # Admin dashboard view: drafts are intentionally included (no published filter).
    admin = _admin(db_session)
    draft = app_service.create_app(db_session, AppCreate(name="Draft"), admin.id)  # unpublished
    draft.download_count = 1000
    db_session.commit()
    top = stats_service.top_apps(db_session, n=5)
    assert "draft" in [a.slug for a in top.by_downloads]


def test_downloads_by_day_groups_recent(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin, "Alpha")
    today = datetime.utcnow()
    db_session.add(Download(app_id=app.id, downloaded_at=today))
    db_session.add(Download(app_id=app.id, downloaded_at=today))
    db_session.commit()
    points = stats_service.downloads_by_day(db_session, days=30)
    assert len(points) == 1
    assert points[0].count == 2


def test_downloads_by_day_excludes_old(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin, "Alpha")
    old = datetime.utcnow() - timedelta(days=99)
    db_session.add(Download(app_id=app.id, downloaded_at=old))
    db_session.commit()
    assert stats_service.downloads_by_day(db_session, days=30) == []


def test_category_breakdown(db_session):
    admin = _admin(db_session)
    cat = Category(name="Games", slug="games")
    db_session.add(cat); db_session.commit(); db_session.refresh(cat)
    _published_app(db_session, admin, "PixelQuest", downloads=5, category=cat.id)
    rows = stats_service.category_breakdown(db_session)
    games = [r for r in rows if r.category == "Games"][0]
    assert games.app_count == 1
    assert games.download_count == 5
