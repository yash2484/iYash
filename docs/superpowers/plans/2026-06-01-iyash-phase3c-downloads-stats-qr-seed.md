# iYash Phase 3c — Downloads, Stats, QR, Seed Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Complete the Phase 3 backend by adding authenticated/anonymous release downloads with logging + counters, admin statistics endpoints, a QR-code endpoint, and a non-destructive database seed script — all TDD against the unchanged Phase 1 schema.

**Architecture:** Strict layered per CLAUDE.md (thin route → service → model). Download + QR endpoints live under the existing `/api/apps` prefix (in `apps.py`); stats endpoints under `/api/admin` (in `admin.py`). New aggregate logic goes in `stats_service.py`; download logic extends `app_service` (`register_download`) and `file_service` (`resolve_path`); QR generation is a pure util (`utils/qrcode_util.py`, no DB). Services raise `HTTPException(status_code, detail={"detail":..,"code":..})`, matching Phases 2/3a/3b. The mounted-but-empty `downloads.py` router stays an unused stub — the spec routes downloads under `/api/apps/{slug}/download`, not `/api/downloads`.

**Tech Stack:** FastAPI 0.115 (`FileResponse`, `Request`), SQLAlchemy 2.0, pydantic v2, `qrcode[pil]==8.0` + `pillow` (already in `requirements.txt`), pytest 8.3 + TestClient. No new dependencies, no model changes, no Alembic migration.

**Spec:** `docs/superpowers/specs/2026-05-18-iyash-phase3-backend-core-design.md` (Plan 3c scope: §5 Plan 3c table, §6 signatures, §7 error codes, §8 file rules).

---

## File Map

```
backend/
├── app/
│   ├── schemas/stats.py                # CREATE — StatsOverview/TopApp/TopApps/DownloadsTimePoint/CategoryBreakdownItem
│   ├── schemas/__init__.py             # MODIFY — re-export stats schemas
│   ├── services/stats_service.py       # IMPLEMENT — overview/top_apps/downloads_by_day/category_breakdown
│   ├── services/file_service.py        # MODIFY — add resolve_path(); delete_file reuses it
│   ├── services/app_service.py         # MODIFY — add register_download() + _friendly_filename()
│   ├── api/routes/admin.py             # MODIFY — add 4 /stats/* routes
│   ├── api/routes/apps.py              # MODIFY — add /{slug}/download and /{slug}/qr routes
│   ├── utils/qrcode_util.py            # CREATE — build_qr_png()
│   └── config.py                       # MODIFY — add SEED_ADMIN_* settings
├── seed.py                             # CREATE — run_seed() + CLI main()
└── tests/
    ├── test_stats_service.py           # CREATE
    ├── test_stats_routes.py            # CREATE
    ├── test_qrcode.py                  # CREATE (util + route)
    ├── test_download_service.py        # CREATE
    ├── test_download_route.py          # CREATE
    └── test_seed.py                    # CREATE
```

`stats_service.py` is currently an empty docstring stub; `admin.py` / `apps.py` are implemented (3a) and only get new routes appended. Routers are already mounted in `main.py`.

---

## Task 1: Stats Schemas (TDD)

**Files:**
- Create: `backend/app/schemas/stats.py`
- Modify: `backend/app/schemas/__init__.py`
- Test: `backend/tests/test_stats_service.py` (one import test first; service tests added in Task 2)

- [ ] **Step 1: Create `backend/app/schemas/stats.py`**

```python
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
```

- [ ] **Step 2: Re-export from `backend/app/schemas/__init__.py`** (append at the end):

```python
from app.schemas.stats import (
    StatsOverview, TopApp, TopApps, DownloadsTimePoint, CategoryBreakdownItem,
)

__all__ += ["StatsOverview", "TopApp", "TopApps", "DownloadsTimePoint", "CategoryBreakdownItem"]
```

- [ ] **Step 3: Write the failing import test — `backend/tests/test_stats_service.py`**

```python
def test_stats_schemas_importable():
    from app.schemas import (
        StatsOverview, TopApp, TopApps, DownloadsTimePoint, CategoryBreakdownItem,
    )
    o = StatsOverview(total_apps=1, published_apps=1, total_downloads=0,
                      total_reviews=0, average_rating=0.0, total_users=1)
    assert o.total_apps == 1
```

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_stats_service.py -v`
Expected: `1 passed` (schemas import cleanly).

- [ ] **Step 5: Commit**

```bash
git add backend/app/schemas/stats.py backend/app/schemas/__init__.py backend/tests/test_stats_service.py
git commit -m "feat(3c): stats DTOs (overview/top-apps/downloads/categories)"
```

---

## Task 2: `stats_service` (TDD)

**Files:**
- Modify: `backend/app/services/stats_service.py`
- Modify: `backend/tests/test_stats_service.py` (append service tests)

- [ ] **Step 1: Append failing tests to `backend/tests/test_stats_service.py`**

```python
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
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_stats_service.py -v -k "overview or top_apps or downloads_by_day or category"`
Expected: `AttributeError` — `stats_service` has no `overview`.

- [ ] **Step 3: Replace `backend/app/services/stats_service.py`**

```python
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
    """Return the top N apps by download count and by average rating."""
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
```

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_stats_service.py -v`
Expected: `6 passed` (1 schema import + 5 service).

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/stats_service.py backend/tests/test_stats_service.py
git commit -m "feat(3c): stats_service overview/top-apps/downloads-by-day/category-breakdown (TDD)"
```

---

## Task 3: Stats Routes (TDD)

**Files:**
- Modify: `backend/app/api/routes/admin.py`
- Test: `backend/tests/test_stats_routes.py`

- [ ] **Step 1: Write the failing tests — `backend/tests/test_stats_routes.py`**

```python
def _setup(client):
    admin = client.post("/api/auth/register", json={
        "username": "admin", "email": "a@e.com", "password": "test1234"}).json()
    user = client.post("/api/auth/register", json={
        "username": "bob", "email": "b@e.com", "password": "test1234"}).json()
    at = admin["access_token"]
    client.post("/api/admin/apps", headers={"Authorization": f"Bearer {at}"}, json={"name": "Game"})
    return at, user["access_token"]


def test_stats_requires_admin(client):
    _, user_token = _setup(client)
    r = client.get("/api/admin/stats/overview", headers={"Authorization": f"Bearer {user_token}"})
    assert r.status_code == 403
    assert r.json()["detail"]["code"] == "FORBIDDEN"


def test_overview_route(client):
    at, _ = _setup(client)
    r = client.get("/api/admin/stats/overview", headers={"Authorization": f"Bearer {at}"})
    assert r.status_code == 200
    body = r.json()
    assert body["total_apps"] == 1
    assert body["total_users"] == 2


def test_top_apps_route(client):
    at, _ = _setup(client)
    r = client.get("/api/admin/stats/top-apps?n=3", headers={"Authorization": f"Bearer {at}"})
    assert r.status_code == 200
    assert "by_downloads" in r.json() and "by_rating" in r.json()


def test_downloads_route(client):
    at, _ = _setup(client)
    r = client.get("/api/admin/stats/downloads?days=7", headers={"Authorization": f"Bearer {at}"})
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_categories_route(client):
    at, _ = _setup(client)
    r = client.get("/api/admin/stats/categories", headers={"Authorization": f"Bearer {at}"})
    assert r.status_code == 200
    assert isinstance(r.json(), list)
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_stats_routes.py -v`
Expected: failures — 404 (routes not implemented).

- [ ] **Step 3: Append stats routes to `backend/app/api/routes/admin.py`**

First extend the imports at the top of the file. Change:
```python
from fastapi import APIRouter, Depends, File, UploadFile, status
```
to:
```python
from fastapi import APIRouter, Depends, File, Query, UploadFile, status
```
and add below the existing service import line (`from app.services import app_service, file_service`):
```python
from app.services import stats_service
from app.schemas.stats import (
    CategoryBreakdownItem, DownloadsTimePoint, StatsOverview, TopApps,
)
```

Then append these routes at the end of the file:

```python
@router.get("/stats/overview", response_model=StatsOverview)
async def stats_overview(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return stats_service.overview(db)


@router.get("/stats/top-apps", response_model=TopApps)
async def stats_top_apps(
    n: int = Query(default=5, ge=1, le=50),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return stats_service.top_apps(db, n)


@router.get("/stats/downloads", response_model=list[DownloadsTimePoint])
async def stats_downloads(
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return stats_service.downloads_by_day(db, days)


@router.get("/stats/categories", response_model=list[CategoryBreakdownItem])
async def stats_categories(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return stats_service.category_breakdown(db)
```

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_stats_routes.py -v`
Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/routes/admin.py backend/tests/test_stats_routes.py
git commit -m "feat(3c): admin stats routes (overview/top-apps/downloads/categories) (TDD)"
```

---

## Task 4: QR Code Util + Route (TDD)

**Files:**
- Create: `backend/app/utils/qrcode_util.py`
- Modify: `backend/app/api/routes/apps.py`
- Test: `backend/tests/test_qrcode.py`

- [ ] **Step 1: Write the failing tests — `backend/tests/test_qrcode.py`**

```python
def test_build_qr_png_returns_png_bytes():
    from app.utils.qrcode_util import build_qr_png
    data = build_qr_png("http://localhost/apps/demo")
    assert isinstance(data, bytes)
    assert data[:8] == b"\x89PNG\r\n\x1a\n"   # PNG signature


def _admin_and_app(client):
    admin = client.post("/api/auth/register", json={
        "username": "admin", "email": "a@e.com", "password": "test1234"}).json()
    at = admin["access_token"]
    slug = client.post("/api/admin/apps", headers={"Authorization": f"Bearer {at}"},
                       json={"name": "Demo"}).json()["slug"]
    client.patch(f"/api/admin/apps/{slug}", headers={"Authorization": f"Bearer {at}"},
                 json={"is_published": True})
    return slug


def test_qr_route_returns_png(client):
    slug = _admin_and_app(client)
    r = client.get(f"/api/apps/{slug}/qr")
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    assert r.content[:8] == b"\x89PNG\r\n\x1a\n"
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_qrcode.py -v`
Expected: `ModuleNotFoundError`/404 — util + route missing.

- [ ] **Step 3: Create `backend/app/utils/qrcode_util.py`**

```python
"""QR-code PNG generation (pure util — no DB or business logic)."""
import io

import qrcode


def build_qr_png(url: str) -> bytes:
    """Return PNG bytes encoding `url` as a QR code."""
    img = qrcode.make(url)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
```

- [ ] **Step 4: Add the QR route to `backend/app/api/routes/apps.py`**

Extend the top imports. Change:
```python
from fastapi import APIRouter, Depends, Query
```
to:
```python
from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import FileResponse
```
(`Request` + `FileResponse` are used by the download route in Task 6; adding them now keeps the import block stable.)

Add these imports below the existing ones:
```python
from app.config import get_settings
from app.utils.qrcode_util import build_qr_png
```

Append this route at the end of the file (two-segment path, never collides with `/{slug}`):
```python
@router.get("/{slug}/qr")
async def app_qr_code(
    slug: str,
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    app = app_service.get_app(db, slug, viewer)
    settings = get_settings()
    png = build_qr_png(f"{settings.APP_URL}/apps/{app.slug}")
    return Response(content=png, media_type="image/png")
```

- [ ] **Step 5: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_qrcode.py -v`
Expected: `2 passed`

- [ ] **Step 6: Commit**

```bash
git add backend/app/utils/qrcode_util.py backend/app/api/routes/apps.py backend/tests/test_qrcode.py
git commit -m "feat(3c): QR util + GET /api/apps/{slug}/qr (TDD)"
```

---

## Task 5: Download Registration Service (TDD)

**Files:**
- Modify: `backend/app/services/file_service.py` (add `resolve_path`; `delete_file` reuses it)
- Modify: `backend/app/services/app_service.py` (add `register_download` + `_friendly_filename`)
- Test: `backend/tests/test_download_service.py`

- [ ] **Step 1: Write the failing tests — `backend/tests/test_download_service.py`**

```python
import io
import os

import pytest
from fastapi import HTTPException, UploadFile
from app.services import app_service, version_service
from app.schemas import AppCreate, AppVersionCreate
from app.models import User, Download


def _admin(db):
    u = User(username="admin", email="a@e.com", hashed_password="x", is_admin=True)
    db.add(u); db.commit(); db.refresh(u)
    return u


def _published_app(db, admin, name="Game"):
    app = app_service.create_app(db, AppCreate(name=name), admin.id)
    app.is_published = True
    db.commit()
    return app


def _zip(name="game.zip"):
    return UploadFile(filename=name, file=io.BytesIO(b"PK\x03\x04gamedata"),
                      headers={"content-type": "application/zip"})


def test_register_download_resolves_latest_and_increments(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="1.0.0"), _zip())
    v2 = version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="2.0.0"), _zip("game2.zip"))
    path, filename = app_service.register_download(db_session, app.slug, None, None, "1.2.3.4", "pytest-UA")
    assert os.path.isfile(path)
    assert filename == "game2.zip"          # latest version, uuid prefix stripped
    db_session.refresh(app); db_session.refresh(v2)
    assert app.download_count == 1
    assert v2.download_count == 1
    assert db_session.query(Download).count() == 1
    row = db_session.query(Download).first()
    assert row.ip_address == "1.2.3.4"
    assert row.user_agent == "pytest-UA"
    assert row.version_id == v2.id


def test_register_download_specific_version(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    v1 = version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="1.0.0"), _zip())
    version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="2.0.0"), _zip("game2.zip"))
    _, filename = app_service.register_download(db_session, app.slug, v1.id, None, None, None)
    assert filename == "game.zip"


def test_register_download_no_release_404(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)   # no versions
    with pytest.raises(HTTPException) as exc:
        app_service.register_download(db_session, app.slug, None, None, None, None)
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "NO_RELEASE_AVAILABLE"


def test_register_download_unknown_version_404(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="1.0.0"), _zip())
    with pytest.raises(HTTPException) as exc:
        app_service.register_download(db_session, app.slug, 9999, None, None, None)
    assert exc.value.detail["code"] == "NO_RELEASE_AVAILABLE"


def test_register_download_draft_hidden_404(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = app_service.create_app(db_session, AppCreate(name="Draft"), admin.id)  # unpublished
    version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="1.0.0"), _zip())
    with pytest.raises(HTTPException) as exc:
        app_service.register_download(db_session, app.slug, None, None, None, None)  # anonymous viewer
    assert exc.value.detail["code"] == "APP_NOT_FOUND"
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_download_service.py -v`
Expected: `AttributeError` — `app_service` has no `register_download`.

- [ ] **Step 3: Add `resolve_path` to `backend/app/services/file_service.py`**

Insert this function above `delete_file`:
```python
def resolve_path(url_or_path: str | None) -> str | None:
    """Resolve a stored `/uploads/...` URL (or disk path) to an absolute disk
    path inside UPLOAD_DIR. Returns None if empty or the path escapes UPLOAD_DIR
    (path-traversal guard). Does not check existence."""
    if not url_or_path:
        return None
    settings = get_settings()
    upload_root = os.path.abspath(settings.UPLOAD_DIR)
    if url_or_path.startswith("/uploads/"):
        rel = url_or_path[len("/uploads/"):]
        candidate = os.path.abspath(os.path.join(upload_root, rel))
    else:
        candidate = os.path.abspath(url_or_path)
    try:
        common = os.path.commonpath([upload_root, candidate])
    except ValueError:
        return None  # different drives — definitely not inside upload_root
    return candidate if common == upload_root else None
```

Then DRY `delete_file` to reuse it — replace the entire body of `delete_file` with:
```python
def delete_file(url_or_path: str | None) -> None:
    """Delete a stored file given its public URL or disk path. No-op if the
    file is missing or the resolved path escapes UPLOAD_DIR (path-traversal guard)."""
    candidate = resolve_path(url_or_path)
    if candidate and os.path.isfile(candidate):
        os.remove(candidate)
```

- [ ] **Step 4: Add `register_download` + `_friendly_filename` to `backend/app/services/app_service.py`**

Extend the top imports. Change:
```python
import logging
import math
```
to:
```python
import logging
import math
import os
```
and change:
```python
from app.models import App, Category, User
```
to:
```python
from app.models import App, AppVersion, Category, Download, User
```

Append at the end of the file:
```python
def _friendly_filename(file_path: str) -> str:
    """Recover a human download name from a stored `{uuid}_{original}` filename."""
    base = os.path.basename(file_path)
    return base.split("_", 1)[1] if "_" in base else base


def register_download(
    db: Session,
    slug: str,
    version_id: int | None,
    user: User | None,
    ip: str | None,
    ua: str | None,
) -> tuple[str, str]:
    """Log a download, bump app + version counters, and return (disk_path, filename).

    Resolves the requested version (or the latest version with a release file),
    inserts a Download row, increments both counters, and returns the on-disk path
    plus a friendly download filename.

    Raises:
        HTTPException 404 APP_NOT_FOUND (unknown/draft hidden from viewer),
            404 NO_RELEASE_AVAILABLE (no downloadable release / missing file).
    """
    app = get_app(db, slug, user)
    if version_id is not None:
        version = db.get(AppVersion, version_id)
        if version is None or version.app_id != app.id or not version.file_path:
            raise _not_found("NO_RELEASE_AVAILABLE", f"No downloadable release for version {version_id}")
    else:
        version = (
            db.query(AppVersion)
            .filter(AppVersion.app_id == app.id, AppVersion.file_path.isnot(None))
            .order_by(AppVersion.created_at.desc(), AppVersion.id.desc())
            .first()
        )
        if version is None:
            raise _not_found("NO_RELEASE_AVAILABLE", f"App '{slug}' has no downloadable release")
    disk_path = file_service.resolve_path(version.file_path)
    if disk_path is None or not os.path.isfile(disk_path):
        raise _not_found("NO_RELEASE_AVAILABLE", "Release file is missing on disk")
    db.add(Download(
        app_id=app.id,
        version_id=version.id,
        user_id=user.id if user else None,
        ip_address=ip,
        user_agent=ua,
    ))
    app.download_count = (app.download_count or 0) + 1
    version.download_count = (version.download_count or 0) + 1
    db.commit()
    return disk_path, _friendly_filename(version.file_path)
```

- [ ] **Step 5: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_download_service.py tests/test_file_service.py -v`
Expected: download-service `5 passed`, and the existing `test_file_service.py` still green (the `delete_file` refactor is behavior-preserving).

- [ ] **Step 6: Commit**

```bash
git add backend/app/services/file_service.py backend/app/services/app_service.py backend/tests/test_download_service.py
git commit -m "feat(3c): register_download + file_service.resolve_path (TDD)"
```

---

## Task 6: Download Route (TDD)

**Files:**
- Modify: `backend/app/api/routes/apps.py` (add `/{slug}/download`)
- Test: `backend/tests/test_download_route.py`

- [ ] **Step 1: Write the failing tests — `backend/tests/test_download_route.py`**

```python
import io


def _setup(client):
    admin = client.post("/api/auth/register", json={
        "username": "admin", "email": "a@e.com", "password": "test1234"}).json()
    at = admin["access_token"]
    slug = client.post("/api/admin/apps", headers={"Authorization": f"Bearer {at}"},
                       json={"name": "Game"}).json()["slug"]
    client.patch(f"/api/admin/apps/{slug}", headers={"Authorization": f"Bearer {at}"},
                 json={"is_published": True})
    return at, slug


def _upload_version(client, at, slug):
    return client.post(f"/api/versions/{slug}", headers={"Authorization": f"Bearer {at}"},
                       data={"version_string": "1.0.0"},
                       files={"file": ("game.zip", io.BytesIO(b"PK\x03\x04gamedata"), "application/zip")})


def test_download_returns_file_and_counts(client, tmp_uploads):
    at, slug = _setup(client)
    _upload_version(client, at, slug)
    r = client.get(f"/api/apps/{slug}/download")
    assert r.status_code == 200
    assert r.content == b"PK\x03\x04gamedata"
    assert "attachment" in r.headers["content-disposition"]
    assert "game.zip" in r.headers["content-disposition"]
    # counter bumped (visible on app detail)
    detail = client.get(f"/api/apps/{slug}").json()
    assert detail["download_count"] == 1


def test_download_no_release_404(client, tmp_uploads):
    at, slug = _setup(client)   # published, but no version uploaded
    r = client.get(f"/api/apps/{slug}/download")
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "NO_RELEASE_AVAILABLE"


def test_download_unknown_app_404(client, tmp_uploads):
    r = client.get("/api/apps/ghost/download")
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "APP_NOT_FOUND"
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_download_route.py -v`
Expected: failures — 404 with wrong/empty body (route not implemented).

- [ ] **Step 3: Add the download route to `backend/app/api/routes/apps.py`**

(`Request` and `FileResponse` were already imported in Task 4 Step 4.) Append at the end of the file:
```python
@router.get("/{slug}/download")
async def download_app(
    slug: str,
    request: Request,
    version_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    path, filename = app_service.register_download(
        db, slug, version_id, viewer,
        request.client.host if request.client else None,
        request.headers.get("user-agent"),
    )
    return FileResponse(path, filename=filename, media_type="application/octet-stream")
```

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_download_route.py -v`
Expected: `3 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/routes/apps.py backend/tests/test_download_route.py
git commit -m "feat(3c): GET /api/apps/{slug}/download with logging + counters (TDD)"
```

---

## Task 7: Seed Script (TDD)

**Files:**
- Modify: `backend/app/config.py` (add `SEED_ADMIN_*`)
- Create: `backend/seed.py`
- Test: `backend/tests/test_seed.py`

- [ ] **Step 1: Add seed-admin settings to `backend/app/config.py`**

Insert after the `UPLOAD_DIR` / `MAX_UPLOAD_SIZE_MB` lines (inside `Settings`):
```python
    SEED_ADMIN_USERNAME: str = "admin"
    SEED_ADMIN_EMAIL: str = "admin@iyash.local"
    SEED_ADMIN_PASSWORD: str = "changeme123"
```

- [ ] **Step 2: Write the failing tests — `backend/tests/test_seed.py`**

```python
from app.models import App, Category, User, Review


def test_run_seed_populates_catalog(db_session, tmp_uploads):
    from seed import run_seed
    result = run_seed(db_session)
    assert result["status"] == "seeded"
    assert db_session.query(App).count() == 8
    assert db_session.query(Category).count() == 6
    assert db_session.query(User).filter(User.is_admin.is_(True)).count() == 1
    assert db_session.query(Review).count() > 0
    # ratings recalculated for every seeded app (all have reviews)
    assert db_session.query(App).filter(App.average_rating > 0).count() == 8


def test_run_seed_is_non_destructive(db_session, tmp_uploads):
    from seed import run_seed
    run_seed(db_session)
    again = run_seed(db_session)
    assert again["status"] == "skipped"
    assert db_session.query(App).count() == 8


def test_run_seed_force_rewipes(db_session, tmp_uploads):
    from seed import run_seed
    run_seed(db_session)
    forced = run_seed(db_session, force=True)
    assert forced["status"] == "seeded"
    assert db_session.query(App).count() == 8
```

- [ ] **Step 3: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_seed.py -v`
Expected: `ModuleNotFoundError: No module named 'seed'`.

- [ ] **Step 4: Create `backend/seed.py`**

```python
"""Database seed script — Phase 3c.

Non-destructive by default: aborts (status="skipped") if the catalog already
has apps. Pass --force (CLI) or force=True to wipe the catalog + files first.
Usage: `python seed.py` or `python seed.py --force`.
"""
from __future__ import annotations

import argparse
import os
import uuid

from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal
from app.models import App, AppVersion, Category, Review, Screenshot, User
from app.services import file_service, review_service
from app.utils.security import hash_password
from app.utils.slug import slugify

_CATEGORIES = [
    {"name": "Productivity", "icon": "list-checks", "description": "Get things done"},
    {"name": "Games", "icon": "gamepad", "description": "Play and have fun"},
    {"name": "Developer Tools", "icon": "wrench", "description": "For builders"},
    {"name": "Utilities", "icon": "tool", "description": "Handy helpers"},
    {"name": "Media", "icon": "clapperboard", "description": "Audio and video"},
    {"name": "Education", "icon": "book", "description": "Learn something new"},
]

# (name, tagline, category_index, [ratings...])
_APPS = [
    ("Calculator Plus", "A better calculator", 3, [5, 4]),
    ("TaskFlow", "Kanban for one", 0, [4, 5, 4]),
    ("PixelQuest", "Retro platformer", 1, [5]),
    ("GitDash", "Your repos at a glance", 2, [4, 3]),
    ("NoteNest", "Markdown notes that sync", 0, [5, 5]),
    ("SoundWave", "Lightweight audio player", 4, [3, 4]),
    ("FlashLearn", "Spaced-repetition flashcards", 5, [5, 4, 5]),
    ("ConvertIt", "Unit & file converter", 3, [4]),
]

_PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64
_ZIP = b"PK\x03\x04" + b"0" * 64


def _write_placeholder(kind: str, original: str, data: bytes) -> str:
    """Write placeholder bytes under UPLOAD_DIR/<kind>/ and return its public URL."""
    settings = get_settings()
    dest_dir = os.path.join(settings.UPLOAD_DIR, kind)
    os.makedirs(dest_dir, exist_ok=True)
    filename = f"{uuid.uuid4().hex}_{original}"
    with open(os.path.join(dest_dir, filename), "wb") as out:
        out.write(data)
    return f"/uploads/{kind}/{filename}"


def _wipe(db: Session) -> None:
    """Delete every app (cascades to versions/screenshots/reviews/downloads) + files."""
    for app in db.query(App).all():
        file_service.delete_file(app.icon_url)
        for v in app.versions:
            file_service.delete_file(v.file_path)
        for s in app.screenshots:
            file_service.delete_file(s.file_path)
        db.delete(app)
    db.commit()


def run_seed(db: Session, *, force: bool = False) -> dict:
    """Seed the catalog. Returns a dict with status="seeded"|"skipped" and counts."""
    existing = db.query(App).count()
    if existing and not force:
        return {"status": "skipped", "reason": f"{existing} apps already exist; pass --force to wipe"}
    if existing and force:
        _wipe(db)

    settings = get_settings()
    admin = db.query(User).filter(User.email == settings.SEED_ADMIN_EMAIL).first()
    if admin is None:
        admin = User(
            username=settings.SEED_ADMIN_USERNAME,
            email=settings.SEED_ADMIN_EMAIL,
            hashed_password=hash_password(settings.SEED_ADMIN_PASSWORD),
            is_admin=True,
        )
        db.add(admin)

    reviewers = []
    for i in range(1, 4):
        u = db.query(User).filter(User.username == f"demo{i}").first()
        if u is None:
            u = User(
                username=f"demo{i}",
                email=f"demo{i}@iyash.local",
                hashed_password=hash_password("demopass123"),
                is_admin=False,
            )
            db.add(u)
        reviewers.append(u)
    db.flush()

    categories = []
    for c in _CATEGORIES:
        cat = Category(name=c["name"], slug=slugify(c["name"]), icon=c["icon"], description=c["description"])
        db.add(cat)
        categories.append(cat)
    db.flush()

    apps = []
    for name, tagline, cat_idx, ratings in _APPS:
        app = App(
            name=name,
            slug=slugify(name),
            tagline=tagline,
            description=f"{name} — {tagline}. Seeded demo app.",
            category_id=categories[cat_idx].id,
            icon_url=_write_placeholder("icons", "icon.png", _PNG),
            is_published=True,
            is_featured=(cat_idx == 0),
            created_by=admin.id,
        )
        db.add(app)
        db.flush()
        db.add(Screenshot(
            app_id=app.id,
            file_path=_write_placeholder("screenshots", "shot.png", _PNG),
            caption="Main screen",
            sort_order=0,
        ))
        db.add(AppVersion(
            app_id=app.id,
            version_string="1.0.0",
            changelog="Initial release",
            platform="web",
            file_path=_write_placeholder("releases", f"{slugify(name)}.zip", _ZIP),
            file_size=len(_ZIP),
            sha256_hash="0" * 64,
        ))
        for rating, reviewer in zip(ratings, reviewers):
            db.add(Review(app_id=app.id, user_id=reviewer.id, rating=rating, body="Great app!"))
        db.flush()
        review_service.recalculate_rating(db, app)
        apps.append(app)

    db.commit()
    return {
        "status": "seeded",
        "users": 1 + len(reviewers),
        "categories": len(categories),
        "apps": len(apps),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed the iYash catalog.")
    parser.add_argument("--force", action="store_true", help="Wipe existing catalog first")
    args = parser.parse_args()
    db = SessionLocal()
    try:
        print(run_seed(db, force=args.force))
    finally:
        db.close()


if __name__ == "__main__":
    main()
```

- [ ] **Step 5: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_seed.py -v`
Expected: `3 passed`

- [ ] **Step 6: Commit**

```bash
git add backend/app/config.py backend/seed.py backend/tests/test_seed.py
git commit -m "feat(3c): non-destructive seed.py + SEED_ADMIN_* settings (TDD)"
```

---

## Task 8: End-to-End Verification + Phase 3 Completion

- [ ] **Step 1: Full test suite**

Run: `cd backend && python -m pytest tests/ -q`
Expected: all green. Prior 130 (Plan 3b) + Task1 (1) + stats_service (5) + stats_routes (5) + qrcode (2) + download_service (5) + download_route (3) + seed (3) = **154 passed**, 0 failed.

- [ ] **Step 2: Boot server against a throwaway DB on a free port**

```powershell
cd backend
Remove-Item -ErrorAction SilentlyContinue p3c.db
$env:DATABASE_URL = "sqlite:///./p3c.db"
python -m alembic upgrade head
```
Then start uvicorn in the background (Bash tool, run_in_background=true):
`cd backend && DATABASE_URL="sqlite:///./p3c.db" python -m uvicorn app.main:app --port 8775 --log-level warning`
Poll `GET http://localhost:8775/api/health` until 200.

- [ ] **Step 3: Smoke test the 3c surface** (httpx — `requests` is not installed). Verify:
  1. Register admin (first user) → token; register `bob` → token.
  2. `POST /api/admin/apps` {name:"Smoke"} → 201 slug `smoke`; `PATCH /api/admin/apps/smoke` {is_published:true} → 200.
  3. `POST /api/versions/smoke` (admin, multipart zip) → 201.
  4. `GET /api/apps/smoke/download` → 200, body == uploaded bytes, `Content-Disposition` attachment with original filename; `GET /api/apps/smoke` → `download_count` 1.
  5. `GET /api/apps/smoke/qr` → 200, `content-type: image/png`, body starts with PNG signature.
  6. `GET /api/admin/stats/overview` (admin) → 200 with `total_apps`/`total_downloads`/`total_users`; with bob token → 403 FORBIDDEN; `GET /api/admin/stats/top-apps`, `/downloads`, `/categories` → 200.
  7. `GET /api/apps/smoke/download` with no release on a second app → 404 NO_RELEASE_AVAILABLE.
  Record actual responses.

- [ ] **Step 4: Smoke test the seed script against the throwaway DB**

```powershell
cd backend
$env:DATABASE_URL = "sqlite:///./p3c.db"
python seed.py            # existing apps -> prints status "skipped"
python seed.py --force    # wipes + reseeds -> status "seeded", apps 8
```
Confirm the second run reports `'status': 'seeded'` and `'apps': 8`.

- [ ] **Step 5: Stop server and clean up**

Stop the background uvicorn. Then:
```powershell
cd backend
Remove-Item -ErrorAction SilentlyContinue p3c.db, p3c.db-journal, p3c.db-wal
```
Remove any placeholder files seed wrote into the real `uploads/` during Step 4 if they are not wanted (Step 4 ran against `p3c.db` but writes to the configured `UPLOAD_DIR`; inspect `git status` for stray `uploads/` files and `git checkout`/delete as appropriate). Discard any `.pyc` changes with `git checkout -- '*.pyc'`.

- [ ] **Step 6: Final status check**

Run `git status --short`. Expected clean except untracked `.claude/settings.local.json`. Do NOT commit `p3c.db`, `.pyc`, `__pycache__`, or stray `uploads/` placeholder files.

- [ ] **Step 7: Tag Phase 3 complete**

All of Phase 3 (3a + 3b + 3c) is now done on `feat/phase3-backend-core`. Per CLAUDE.md milestone rule, after the work is integrated (finishing-a-development-branch flow — merge to `main` or PR), tag the final commit:
```bash
git tag phase-3-complete
git push origin phase-3-complete
```
(Run the tag step only after the branch is merged/integrated, matching how `phase-2-complete` was tagged at the final commit.)

---

## Self-Review

- **Spec coverage (Plan 3c §5 table):**
  - `GET /api/apps/{slug}/download` (latest or `?version_id=`, Download row with user/IP/UA, `app.download_count` + `version.download_count` increments, `FileResponse` with original filename, 404 when no release) ✓ T5/T6.
  - `GET /api/apps/{slug}/qr` (PNG of `{APP_URL}/apps/{slug}`) ✓ T4.
  - `GET /api/admin/stats/overview` (apps/published/downloads/reviews/avg rating/users) ✓ T2/T3.
  - `GET /api/admin/stats/top-apps` (by downloads + by rating) ✓; `/downloads` (grouped by day, `?days=`) ✓; `/categories` (app + download counts per category) ✓.
  - `python seed.py` (non-destructive; `--force` wipes catalog + files; admin from env, 6 categories, 8 apps with placeholder icon/screenshot/release files, versions + reviews, ratings recalculated) ✓ T7.
- **Error codes (§7):** `NO_RELEASE_AVAILABLE` (404) ✓; reuses `APP_NOT_FOUND` (draft visibility via `get_app`) ✓; `FORBIDDEN` (403) for non-admin stats via `require_admin` ✓; stats pagination bounds via `Query(ge=, le=)` (422) ✓.
- **Service signatures (§6):** `register_download(db, slug, version_id, user, ip, ua) -> (path, filename)` ✓; `file_service.resolve_path` added (used by `register_download`; `delete_file` refactored to reuse it — behavior-preserving, covered by existing `test_file_service.py`) ✓; `stats_service.overview/top_apps/downloads_by_day/category_breakdown` ✓; `utils/qrcode_util.build_qr_png(url) -> bytes` ✓.
- **Placeholder scan:** none — every step has full code or exact commands.
- **Type consistency:** `StatsOverview/TopApp/TopApps/DownloadsTimePoint/CategoryBreakdownItem` defined T1, consumed by `stats_service` (T2) and admin routes (T3); `register_download` (T5) returns `(disk_path, filename)` consumed by the download route (T6); `resolve_path` (T5 file_service) called by `register_download` (T5 app_service); QR route (T4) imports `build_qr_png` (T4 util); `apps.py` import block extended once (T4) to include `Request`/`FileResponse`/`Response` used across T4+T6. `SEED_ADMIN_*` defined in config (T7) read by `seed.run_seed` (T7).
- **Route ordering:** `apps.py` new routes `/{slug}/download` and `/{slug}/qr` are two-segment paths; they never shadow the one-segment `/{slug}` or literal `/search` / `/categories` (existing 3a ordering note remains satisfied). `admin.py` `/stats/*` literals don't collide with `/apps/{slug}`.
- **Decisions deferred (YAGNI per §11):** download counting is raw (no IP dedup); `downloads.py` router left as an unused mounted stub (spec routes downloads under `/api/apps`); `total_downloads` counts `Download` rows as the source of truth.
```
