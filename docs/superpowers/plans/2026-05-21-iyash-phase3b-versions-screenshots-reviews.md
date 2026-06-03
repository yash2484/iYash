# iYash Phase 3b — Versions, Screenshots, Reviews Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement app sub-resources — version management (with release-file upload), screenshot upload/reorder/delete, and user reviews with live `average_rating` recalculation — all TDD, against the existing Phase 1 schema and Phase 3a foundation.

**Architecture:** Strict layered per CLAUDE.md: thin routes → service → models. Since `app_service.py` is already ~237 lines, new logic lives in focused sibling services (`version_service`, `screenshot_service`, `review_service`) per the spec's split rule (§3). `review_service` owns `recalculate_rating` (reviews are its only trigger). One small reusable helper `app_service.get_app_any` resolves an app by slug regardless of publish state for admin sub-resource ops. Services raise `HTTPException(status_code, detail={"detail":..,"code":..})` (same pattern as Phase 2/3a; no `AppError` class).

**Tech Stack:** FastAPI 0.115 (multipart via `python-multipart`, already installed), SQLAlchemy 2.0, pydantic v2, pytest 8.3 + TestClient. No new dependencies.

**Spec:** `docs/superpowers/specs/2026-05-18-iyash-phase3-backend-core-design.md` (Plan 3b scope, §5/§6/§10).

---

## File Map

```
backend/
├── app/
│   ├── services/version_service.py        # CREATE — add/update/delete version
│   ├── services/screenshot_service.py     # CREATE — add/update/reorder/delete screenshot
│   ├── services/review_service.py         # CREATE — recalc rating + review CRUD/list
│   ├── services/app_service.py            # MODIFY — add get_app_any() helper
│   ├── schemas/review.py                  # MODIFY — add PaginatedReviews
│   ├── schemas/screenshot.py              # MODIFY — add ScreenshotReorder
│   ├── schemas/__init__.py                # MODIFY — re-export new schemas
│   ├── api/routes/versions.py             # IMPLEMENT — POST/PATCH/DELETE
│   ├── api/routes/screenshots.py          # IMPLEMENT — POST/PATCH/PUT(reorder)/DELETE
│   └── api/routes/reviews.py              # IMPLEMENT — GET/POST/PATCH/DELETE
└── tests/
    ├── test_version_service.py            # CREATE
    ├── test_versions_routes.py            # CREATE
    ├── test_screenshot_service.py         # CREATE
    ├── test_screenshots_routes.py         # CREATE
    ├── test_review_service.py             # CREATE
    └── test_reviews_routes.py             # CREATE
```

Routers `versions`, `screenshots`, `reviews` are already mounted in `app/main.py` at `/api/versions`, `/api/screenshots`, `/api/reviews` — no `main.py` change needed.

---

## Task 1: New Schemas + `app_service.get_app_any` (TDD)

**Files:**
- Modify: `backend/app/schemas/review.py`
- Modify: `backend/app/schemas/screenshot.py`
- Modify: `backend/app/schemas/__init__.py`
- Modify: `backend/app/services/app_service.py`
- Test: `backend/tests/test_app_service.py` (append one test)

- [ ] **Step 1: Append to `backend/app/schemas/review.py`** (keep existing classes; `BaseModel` already imported):

```python
class PaginatedReviews(BaseModel):
    items: list[ReviewResponse]
    total: int
    page: int
    limit: int
    pages: int
```

- [ ] **Step 2: Append to `backend/app/schemas/screenshot.py`** (keep existing; `BaseModel` already imported):

```python
class ScreenshotReorder(BaseModel):
    ordered_ids: list[int]
```

- [ ] **Step 3: Re-export from `backend/app/schemas/__init__.py`** (append at the end):

```python
from app.schemas.review import PaginatedReviews
from app.schemas.screenshot import ScreenshotReorder

__all__ += ["PaginatedReviews", "ScreenshotReorder"]
```

- [ ] **Step 4: Write the failing test — append to `backend/tests/test_app_service.py`**

```python
def test_get_app_any_returns_draft_without_viewer(db_session):
    admin = _admin(db_session)
    app_service.create_app(db_session, AppCreate(name="Draftish"), admin.id)  # unpublished
    got = app_service.get_app_any(db_session, "draftish")
    assert got.slug == "draftish"


def test_get_app_any_unknown_slug_404(db_session):
    with pytest.raises(HTTPException) as exc:
        app_service.get_app_any(db_session, "nope")
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "APP_NOT_FOUND"
```

- [ ] **Step 5: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_app_service.py -v -k get_app_any`
Expected: `AttributeError: module 'app.services.app_service' has no attribute 'get_app_any'`

- [ ] **Step 6: Append `get_app_any` to `backend/app/services/app_service.py`** (uses the existing private `_get_or_404`):

```python
def get_app_any(db: Session, slug: str) -> App:
    """Fetch an app by slug regardless of publish state (for admin sub-resource ops).

    Raises:
        HTTPException 404 APP_NOT_FOUND if the slug is unknown.
    """
    return _get_or_404(db, slug)
```

- [ ] **Step 7: Verify**

Run:
```powershell
cd backend
python -c "from app.schemas import PaginatedReviews, ScreenshotReorder; print('OK')"
python -m pytest tests/test_app_service.py -v
```
Expected: `OK`, then `25 passed` (23 prior + 2 new).

- [ ] **Step 8: Commit**

```bash
git add backend/app/schemas/ backend/app/services/app_service.py backend/tests/test_app_service.py
git commit -m "feat(3b): PaginatedReviews + ScreenshotReorder schemas + app_service.get_app_any (TDD)"
```

---

## Task 2: `version_service` — add/update/delete (TDD)

**Files:**
- Create: `backend/app/services/version_service.py`
- Test: `backend/tests/test_version_service.py`

- [ ] **Step 1: Write the failing tests — `backend/tests/test_version_service.py`**

```python
import io
import pytest
from fastapi import HTTPException, UploadFile
from app.services import version_service, app_service
from app.schemas import AppCreate, AppVersionCreate, AppVersionUpdate
from app.models import User, AppVersion


def _admin(db):
    u = User(username="admin", email="a@e.com", hashed_password="x", is_admin=True)
    db.add(u); db.commit(); db.refresh(u)
    return u


def _app(db, admin, name="My App"):
    return app_service.create_app(db, AppCreate(name=name), admin.id)


def _upload(name="app.zip", data=b"PK\x03\x04zip", ct="application/zip"):
    return UploadFile(filename=name, file=io.BytesIO(data), headers={"content-type": ct})


def test_add_version_stores_file_and_hash(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    v = version_service.add_version(
        db_session, app.slug,
        AppVersionCreate(version_string="1.0.0", changelog="first", platform="web"),
        _upload(),
    )
    assert v.id is not None
    assert v.app_id == app.id
    assert v.version_string == "1.0.0"
    assert v.file_path.startswith("/uploads/releases/")
    assert v.file_size == len(b"PK\x03\x04zip")
    assert len(v.sha256_hash) == 64


def test_add_version_unknown_app_404(db_session, tmp_uploads):
    with pytest.raises(HTTPException) as exc:
        version_service.add_version(
            db_session, "ghost", AppVersionCreate(version_string="1.0.0"), _upload()
        )
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "APP_NOT_FOUND"


def test_add_version_bad_file_type_400(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    with pytest.raises(HTTPException) as exc:
        version_service.add_version(
            db_session, app.slug, AppVersionCreate(version_string="1.0.0"),
            _upload(name="evil.bat", ct="application/octet-stream"),
        )
    assert exc.value.status_code == 400
    assert exc.value.detail["code"] == "INVALID_FILE_TYPE"


def test_update_version_changelog(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    v = version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="1.0.0"), _upload())
    updated = version_service.update_version(db_session, v.id, AppVersionUpdate(changelog="patched"))
    assert updated.changelog == "patched"
    assert updated.version_string == "1.0.0"


def test_update_version_unknown_404(db_session):
    with pytest.raises(HTTPException) as exc:
        version_service.update_version(db_session, 999, AppVersionUpdate(changelog="x"))
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "VERSION_NOT_FOUND"


def test_delete_version_removes_row(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    v = version_service.add_version(db_session, app.slug, AppVersionCreate(version_string="1.0.0"), _upload())
    version_service.delete_version(db_session, v.id)
    assert db_session.get(AppVersion, v.id) is None
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_version_service.py -v`
Expected: `ModuleNotFoundError`/`AttributeError` — `version_service` has no `add_version`.

- [ ] **Step 3: Write `backend/app/services/version_service.py`**

```python
"""Version service — Phase 3b: app release version management."""
import logging

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.models import AppVersion
from app.schemas import AppVersionCreate, AppVersionUpdate
from app.services import app_service, file_service

_log = logging.getLogger(__name__)


def _version_or_404(db: Session, version_id: int) -> AppVersion:
    """Fetch an AppVersion by id or raise 404 VERSION_NOT_FOUND."""
    version = db.get(AppVersion, version_id)
    if version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"detail": f"No version {version_id}", "code": "VERSION_NOT_FOUND"},
        )
    return version


def add_version(db: Session, app_slug: str, data: AppVersionCreate, upload: UploadFile) -> AppVersion:
    """Upload a release file and create an AppVersion row for the given app.

    Raises:
        HTTPException 404 APP_NOT_FOUND, 400 INVALID_FILE_TYPE, 413 FILE_TOO_LARGE.
    """
    app = app_service.get_app_any(db, app_slug)
    saved = file_service.save_upload(upload, "releases")
    version = AppVersion(
        app_id=app.id,
        version_string=data.version_string,
        changelog=data.changelog,
        platform=data.platform,
        file_path=saved.url,
        file_size=saved.size,
        sha256_hash=saved.sha256,
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    return version


def update_version(db: Session, version_id: int, data: AppVersionUpdate) -> AppVersion:
    """Apply a partial update (changelog) to a version.

    Raises:
        HTTPException 404 VERSION_NOT_FOUND.
    """
    version = _version_or_404(db, version_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(version, field, value)
    db.commit()
    db.refresh(version)
    return version


def delete_version(db: Session, version_id: int) -> None:
    """Delete a version row and best-effort remove its release file.

    Raises:
        HTTPException 404 VERSION_NOT_FOUND.
    """
    version = _version_or_404(db, version_id)
    file_path = version.file_path
    db.delete(version)
    db.commit()
    try:
        file_service.delete_file(file_path)
    except Exception as exc:  # best-effort: a locked file must not break the delete
        _log.warning("Could not delete release file %s: %s", file_path, exc)
```

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_version_service.py -v`
Expected: `6 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/version_service.py backend/tests/test_version_service.py
git commit -m "feat(3b): version_service add/update/delete with release upload (TDD)"
```

---

## Task 3: Version Routes (TDD)

**Files:**
- Modify: `backend/app/api/routes/versions.py`
- Test: `backend/tests/test_versions_routes.py`

- [ ] **Step 1: Write the failing tests — `backend/tests/test_versions_routes.py`**

```python
import io


def _setup(client):
    admin = client.post("/api/auth/register", json={
        "username": "admin", "email": "a@e.com", "password": "test1234"}).json()
    user = client.post("/api/auth/register", json={
        "username": "bob", "email": "b@e.com", "password": "test1234"}).json()
    at = admin["access_token"]
    slug = client.post("/api/admin/apps", headers={"Authorization": f"Bearer {at}"},
                       json={"name": "Game"}).json()["slug"]
    return at, user["access_token"], slug


def _zip():
    return ("game.zip", io.BytesIO(b"PK\x03\x04gamedata"), "application/zip")


def test_upload_version_requires_admin(client, tmp_uploads):
    _, user_token, slug = _setup(client)
    r = client.post(f"/api/versions/{slug}", headers={"Authorization": f"Bearer {user_token}"},
                    data={"version_string": "1.0.0"}, files={"file": _zip()})
    assert r.status_code == 403
    assert r.json()["detail"]["code"] == "FORBIDDEN"


def test_upload_version_happy_path(client, tmp_uploads):
    at, _, slug = _setup(client)
    r = client.post(f"/api/versions/{slug}", headers={"Authorization": f"Bearer {at}"},
                    data={"version_string": "1.2.0", "platform": "web", "changelog": "hi"},
                    files={"file": _zip()})
    assert r.status_code == 201
    body = r.json()
    assert body["version_string"] == "1.2.0"
    assert body["file_path"].startswith("/uploads/releases/")
    assert len(body["sha256_hash"]) == 64


def test_patch_and_delete_version(client, tmp_uploads):
    at, _, slug = _setup(client)
    vid = client.post(f"/api/versions/{slug}", headers={"Authorization": f"Bearer {at}"},
                      data={"version_string": "1.0.0"}, files={"file": _zip()}).json()["id"]
    pr = client.patch(f"/api/versions/{vid}", headers={"Authorization": f"Bearer {at}"},
                      json={"changelog": "edited"})
    assert pr.status_code == 200
    assert pr.json()["changelog"] == "edited"
    dr = client.delete(f"/api/versions/{vid}", headers={"Authorization": f"Bearer {at}"})
    assert dr.status_code == 204


def test_delete_unknown_version_404(client):
    at, _, _ = _setup(client)
    r = client.delete("/api/versions/999", headers={"Authorization": f"Bearer {at}"})
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "VERSION_NOT_FOUND"
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_versions_routes.py -v`
Expected: failures — 404/405 (routes not implemented).

- [ ] **Step 3: Replace `backend/app/api/routes/versions.py`**

```python
"""Version management routes — Phase 3b."""
from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.database import get_db
from app.models import User
from app.schemas import AppVersionCreate, AppVersionResponse, AppVersionUpdate
from app.services import version_service

router = APIRouter()


@router.post("/{app_slug}", response_model=AppVersionResponse, status_code=status.HTTP_201_CREATED)
async def upload_version(
    app_slug: str,
    version_string: str = Form(...),
    changelog: str | None = Form(default=None),
    platform: str | None = Form(default=None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    data = AppVersionCreate(version_string=version_string, changelog=changelog, platform=platform)
    return version_service.add_version(db, app_slug, data, file)


@router.patch("/{version_id}", response_model=AppVersionResponse)
async def update_version(
    version_id: int,
    data: AppVersionUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return version_service.update_version(db, version_id, data)


@router.delete("/{version_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_version(
    version_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    version_service.delete_version(db, version_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
```

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_versions_routes.py -v`
Expected: `4 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/routes/versions.py backend/tests/test_versions_routes.py
git commit -m "feat(3b): version routes (upload/patch/delete, admin-gated) (TDD)"
```

---

## Task 4: `screenshot_service` — add/update/reorder/delete (TDD)

**Files:**
- Create: `backend/app/services/screenshot_service.py`
- Test: `backend/tests/test_screenshot_service.py`

- [ ] **Step 1: Write the failing tests — `backend/tests/test_screenshot_service.py`**

```python
import io
import pytest
from fastapi import HTTPException, UploadFile
from app.services import screenshot_service, app_service
from app.schemas import AppCreate, ScreenshotUpdate
from app.models import User, Screenshot


def _admin(db):
    u = User(username="admin", email="a@e.com", hashed_password="x", is_admin=True)
    db.add(u); db.commit(); db.refresh(u)
    return u


def _app(db, admin, name="My App"):
    return app_service.create_app(db, AppCreate(name=name), admin.id)


def _png(name="shot.png"):
    return UploadFile(filename=name, file=io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"0" * 32),
                      headers={"content-type": "image/png"})


def test_add_screenshot_appends_in_order(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    s0 = screenshot_service.add_screenshot(db_session, app.slug, _png(), caption="first")
    s1 = screenshot_service.add_screenshot(db_session, app.slug, _png(), caption="second")
    assert s0.sort_order == 0
    assert s1.sort_order == 1
    assert s0.file_path.startswith("/uploads/screenshots/")
    assert s0.caption == "first"


def test_add_screenshot_unknown_app_404(db_session, tmp_uploads):
    with pytest.raises(HTTPException) as exc:
        screenshot_service.add_screenshot(db_session, "ghost", _png(), caption=None)
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "APP_NOT_FOUND"


def test_add_screenshot_bad_type_400(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    bad = UploadFile(filename="x.exe", file=io.BytesIO(b"MZ"), headers={"content-type": "application/octet-stream"})
    with pytest.raises(HTTPException) as exc:
        screenshot_service.add_screenshot(db_session, app.slug, bad, caption=None)
    assert exc.value.detail["code"] == "INVALID_FILE_TYPE"


def test_update_screenshot_caption(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    s = screenshot_service.add_screenshot(db_session, app.slug, _png(), caption="old")
    updated = screenshot_service.update_screenshot(db_session, s.id, ScreenshotUpdate(caption="new"))
    assert updated.caption == "new"


def test_update_screenshot_unknown_404(db_session):
    with pytest.raises(HTTPException) as exc:
        screenshot_service.update_screenshot(db_session, 999, ScreenshotUpdate(caption="x"))
    assert exc.value.detail["code"] == "SCREENSHOT_NOT_FOUND"


def test_reorder_screenshots(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    a = screenshot_service.add_screenshot(db_session, app.slug, _png(), caption="a")
    b = screenshot_service.add_screenshot(db_session, app.slug, _png(), caption="b")
    c = screenshot_service.add_screenshot(db_session, app.slug, _png(), caption="c")
    result = screenshot_service.reorder_screenshots(db_session, app.slug, [c.id, a.id, b.id])
    assert [s.id for s in result] == [c.id, a.id, b.id]
    assert {s.id: s.sort_order for s in result} == {c.id: 0, a.id: 1, b.id: 2}


def test_reorder_with_foreign_id_404(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    s = screenshot_service.add_screenshot(db_session, app.slug, _png(), caption="a")
    with pytest.raises(HTTPException) as exc:
        screenshot_service.reorder_screenshots(db_session, app.slug, [s.id, 9999])
    assert exc.value.detail["code"] == "SCREENSHOT_NOT_FOUND"


def test_delete_screenshot_removes_row(db_session, tmp_uploads):
    admin = _admin(db_session)
    app = _app(db_session, admin)
    s = screenshot_service.add_screenshot(db_session, app.slug, _png(), caption="a")
    screenshot_service.delete_screenshot(db_session, s.id)
    assert db_session.get(Screenshot, s.id) is None
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_screenshot_service.py -v`
Expected: `AttributeError` — `screenshot_service` has no `add_screenshot`.

- [ ] **Step 3: Write `backend/app/services/screenshot_service.py`**

```python
"""Screenshot service — Phase 3b: screenshot upload, reorder, delete."""
import logging

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.models import Screenshot
from app.schemas import ScreenshotUpdate
from app.services import app_service, file_service

_log = logging.getLogger(__name__)


def _screenshot_or_404(db: Session, screenshot_id: int) -> Screenshot:
    """Fetch a Screenshot by id or raise 404 SCREENSHOT_NOT_FOUND."""
    shot = db.get(Screenshot, screenshot_id)
    if shot is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"detail": f"No screenshot {screenshot_id}", "code": "SCREENSHOT_NOT_FOUND"},
        )
    return shot


def add_screenshot(db: Session, app_slug: str, upload: UploadFile, caption: str | None) -> Screenshot:
    """Upload an image and append a Screenshot at the next sort_order.

    Raises:
        HTTPException 404 APP_NOT_FOUND, 400 INVALID_FILE_TYPE, 413 FILE_TOO_LARGE.
    """
    app = app_service.get_app_any(db, app_slug)
    saved = file_service.save_upload(upload, "screenshots")
    next_order = max((s.sort_order for s in app.screenshots), default=-1) + 1
    shot = Screenshot(app_id=app.id, file_path=saved.url, caption=caption, sort_order=next_order)
    db.add(shot)
    db.commit()
    db.refresh(shot)
    return shot


def update_screenshot(db: Session, screenshot_id: int, data: ScreenshotUpdate) -> Screenshot:
    """Apply a partial update (caption/sort_order) to a screenshot.

    Raises:
        HTTPException 404 SCREENSHOT_NOT_FOUND.
    """
    shot = _screenshot_or_404(db, screenshot_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(shot, field, value)
    db.commit()
    db.refresh(shot)
    return shot


def reorder_screenshots(db: Session, app_slug: str, ordered_ids: list[int]) -> list[Screenshot]:
    """Set sort_order to match the position of each id in ordered_ids.

    Every id must belong to the app.

    Raises:
        HTTPException 404 APP_NOT_FOUND, 404 SCREENSHOT_NOT_FOUND (foreign id).
    """
    app = app_service.get_app_any(db, app_slug)
    by_id = {s.id: s for s in app.screenshots}
    for sid in ordered_ids:
        if sid not in by_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"detail": f"Screenshot {sid} not on this app", "code": "SCREENSHOT_NOT_FOUND"},
            )
    for index, sid in enumerate(ordered_ids):
        by_id[sid].sort_order = index
    db.commit()
    return sorted((by_id[sid] for sid in ordered_ids), key=lambda s: s.sort_order)


def delete_screenshot(db: Session, screenshot_id: int) -> None:
    """Delete a screenshot row and best-effort remove its image file.

    Raises:
        HTTPException 404 SCREENSHOT_NOT_FOUND.
    """
    shot = _screenshot_or_404(db, screenshot_id)
    file_path = shot.file_path
    db.delete(shot)
    db.commit()
    try:
        file_service.delete_file(file_path)
    except Exception as exc:  # best-effort
        _log.warning("Could not delete screenshot file %s: %s", file_path, exc)
```

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_screenshot_service.py -v`
Expected: `8 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/screenshot_service.py backend/tests/test_screenshot_service.py
git commit -m "feat(3b): screenshot_service add/update/reorder/delete (TDD)"
```

---

## Task 5: Screenshot Routes (TDD)

**Files:**
- Modify: `backend/app/api/routes/screenshots.py`
- Test: `backend/tests/test_screenshots_routes.py`

- [ ] **Step 1: Write the failing tests — `backend/tests/test_screenshots_routes.py`**

```python
import io


def _setup(client):
    admin = client.post("/api/auth/register", json={
        "username": "admin", "email": "a@e.com", "password": "test1234"}).json()
    user = client.post("/api/auth/register", json={
        "username": "bob", "email": "b@e.com", "password": "test1234"}).json()
    at = admin["access_token"]
    slug = client.post("/api/admin/apps", headers={"Authorization": f"Bearer {at}"},
                       json={"name": "Game"}).json()["slug"]
    return at, user["access_token"], slug


def _png():
    return ("shot.png", io.BytesIO(b"\x89PNG\r\n\x1a\n" + b"0" * 32), "image/png")


def _add(client, at, slug, caption="c"):
    return client.post(f"/api/screenshots/{slug}", headers={"Authorization": f"Bearer {at}"},
                       data={"caption": caption}, files={"file": _png()})


def test_add_screenshot_requires_admin(client, tmp_uploads):
    _, user_token, slug = _setup(client)
    r = client.post(f"/api/screenshots/{slug}", headers={"Authorization": f"Bearer {user_token}"},
                    data={"caption": "x"}, files={"file": _png()})
    assert r.status_code == 403
    assert r.json()["detail"]["code"] == "FORBIDDEN"


def test_add_screenshot_happy_path(client, tmp_uploads):
    at, _, slug = _setup(client)
    r = _add(client, at, slug, caption="hello")
    assert r.status_code == 201
    body = r.json()
    assert body["caption"] == "hello"
    assert body["file_path"].startswith("/uploads/screenshots/")
    assert body["sort_order"] == 0


def test_reorder_screenshots(client, tmp_uploads):
    at, _, slug = _setup(client)
    a = _add(client, at, slug, "a").json()["id"]
    b = _add(client, at, slug, "b").json()["id"]
    r = client.put(f"/api/screenshots/{slug}/reorder", headers={"Authorization": f"Bearer {at}"},
                   json={"ordered_ids": [b, a]})
    assert r.status_code == 200
    assert [s["id"] for s in r.json()] == [b, a]


def test_patch_and_delete_screenshot(client, tmp_uploads):
    at, _, slug = _setup(client)
    sid = _add(client, at, slug, "a").json()["id"]
    pr = client.patch(f"/api/screenshots/{sid}", headers={"Authorization": f"Bearer {at}"},
                      json={"caption": "renamed"})
    assert pr.status_code == 200
    assert pr.json()["caption"] == "renamed"
    dr = client.delete(f"/api/screenshots/{sid}", headers={"Authorization": f"Bearer {at}"})
    assert dr.status_code == 204
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_screenshots_routes.py -v`
Expected: failures — 404/405 (routes not implemented).

- [ ] **Step 3: Replace `backend/app/api/routes/screenshots.py`**

```python
"""Screenshot management routes — Phase 3b."""
from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.database import get_db
from app.models import User
from app.schemas import ScreenshotReorder, ScreenshotResponse, ScreenshotUpdate
from app.services import screenshot_service

router = APIRouter()


@router.post("/{app_slug}", response_model=ScreenshotResponse, status_code=status.HTTP_201_CREATED)
async def upload_screenshot(
    app_slug: str,
    caption: str | None = Form(default=None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return screenshot_service.add_screenshot(db, app_slug, file, caption)


@router.put("/{app_slug}/reorder", response_model=list[ScreenshotResponse])
async def reorder_screenshots(
    app_slug: str,
    data: ScreenshotReorder,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return screenshot_service.reorder_screenshots(db, app_slug, data.ordered_ids)


@router.patch("/{screenshot_id}", response_model=ScreenshotResponse)
async def update_screenshot(
    screenshot_id: int,
    data: ScreenshotUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return screenshot_service.update_screenshot(db, screenshot_id, data)


@router.delete("/{screenshot_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_screenshot(
    screenshot_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    screenshot_service.delete_screenshot(db, screenshot_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
```

Note: `/{app_slug}/reorder` (two segments) and `/{screenshot_id}` (one segment) never collide; declaration order is safe as written.

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_screenshots_routes.py -v`
Expected: `4 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/routes/screenshots.py backend/tests/test_screenshots_routes.py
git commit -m "feat(3b): screenshot routes (upload/reorder/patch/delete, admin-gated) (TDD)"
```

---

## Task 6: `review_service` — recalculate_rating + create_review + list_reviews (TDD)

**Files:**
- Create: `backend/app/services/review_service.py`
- Test: `backend/tests/test_review_service.py`

- [ ] **Step 1: Write the failing tests — `backend/tests/test_review_service.py`**

```python
import pytest
from fastapi import HTTPException
from app.services import review_service, app_service
from app.schemas import AppCreate, ReviewCreate
from app.models import User


def _admin(db):
    u = User(username="admin", email="a@e.com", hashed_password="x", is_admin=True)
    db.add(u); db.commit(); db.refresh(u)
    return u


def _user(db, name="bob"):
    u = User(username=name, email=f"{name}@e.com", hashed_password="x", is_admin=False)
    db.add(u); db.commit(); db.refresh(u)
    return u


def _published_app(db, admin, name="App"):
    app = app_service.create_app(db, AppCreate(name=name), admin.id)
    app.is_published = True
    db.commit()
    return app


def test_create_review_sets_rating_average(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    u1, u2 = _user(db_session, "u1"), _user(db_session, "u2")
    review_service.create_review(db_session, app.slug, u1, ReviewCreate(rating=4, body="good"))
    review_service.create_review(db_session, app.slug, u2, ReviewCreate(rating=2, body="meh"))
    db_session.refresh(app)
    assert app.average_rating == 3.0


def test_create_duplicate_review_409(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    u = _user(db_session)
    review_service.create_review(db_session, app.slug, u, ReviewCreate(rating=5))
    with pytest.raises(HTTPException) as exc:
        review_service.create_review(db_session, app.slug, u, ReviewCreate(rating=1))
    assert exc.value.status_code == 409
    assert exc.value.detail["code"] == "REVIEW_EXISTS"


def test_create_review_on_draft_hidden_from_user_404(db_session):
    admin = _admin(db_session)
    app = app_service.create_app(db_session, AppCreate(name="Draft"), admin.id)  # unpublished
    u = _user(db_session)
    with pytest.raises(HTTPException) as exc:
        review_service.create_review(db_session, app.slug, u, ReviewCreate(rating=5))
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "APP_NOT_FOUND"


def test_list_reviews_paginated_newest_first(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    u1, u2 = _user(db_session, "u1"), _user(db_session, "u2")
    review_service.create_review(db_session, app.slug, u1, ReviewCreate(rating=4))
    review_service.create_review(db_session, app.slug, u2, ReviewCreate(rating=5))
    page = review_service.list_reviews(db_session, app.slug, page=1, limit=10, viewer=None)
    assert page.total == 2
    assert page.pages == 1
    assert len(page.items) == 2
    assert page.items[0].user is not None
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_review_service.py -v`
Expected: `AttributeError` — `review_service` has no `create_review`.

- [ ] **Step 3: Write `backend/app/services/review_service.py`**

```python
"""Review service — Phase 3b: user reviews and live app rating recalculation."""
import math

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import App, Review, User
from app.schemas import ReviewCreate, ReviewUpdate
from app.schemas.review import PaginatedReviews, ReviewResponse
from app.services import app_service


def _review_or_404(db: Session, review_id: int) -> Review:
    """Fetch a Review by id or raise 404 REVIEW_NOT_FOUND."""
    review = db.get(Review, review_id)
    if review is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"detail": f"No review {review_id}", "code": "REVIEW_NOT_FOUND"},
        )
    return review


def recalculate_rating(db: Session, app: App) -> None:
    """Recompute app.average_rating as the mean of its reviews (0.0 if none).

    Mutates the app in the session; the caller is responsible for committing.
    """
    avg = db.query(func.avg(Review.rating)).filter(Review.app_id == app.id).scalar()
    app.average_rating = round(float(avg), 2) if avg is not None else 0.0


def create_review(db: Session, app_slug: str, user: User, data: ReviewCreate) -> Review:
    """Create the user's review for an app they can see, then recalc rating.

    Raises:
        HTTPException 404 APP_NOT_FOUND (unknown/draft hidden from this user),
            409 REVIEW_EXISTS if the user already reviewed this app.
    """
    app = app_service.get_app(db, app_slug, user)
    existing = (
        db.query(Review)
        .filter(Review.app_id == app.id, Review.user_id == user.id)
        .first()
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"detail": "You have already reviewed this app", "code": "REVIEW_EXISTS"},
        )
    review = Review(app_id=app.id, user_id=user.id, rating=data.rating, body=data.body)
    db.add(review)
    db.flush()
    recalculate_rating(db, app)
    db.commit()
    db.refresh(review)
    return review


def list_reviews(db: Session, app_slug: str, *, page: int, limit: int, viewer: User | None) -> PaginatedReviews:
    """Return a paginated list of an app's reviews, newest first.

    Raises:
        HTTPException 404 APP_NOT_FOUND (unknown/draft hidden from viewer).
    """
    app = app_service.get_app(db, app_slug, viewer)
    base = (
        db.query(Review)
        .filter(Review.app_id == app.id)
        .order_by(Review.created_at.desc())
    )
    total = base.count()
    pages = math.ceil(total / limit) if total else 0
    rows = base.offset((page - 1) * limit).limit(limit).all()
    return PaginatedReviews(
        items=[ReviewResponse.model_validate(r) for r in rows],
        total=total,
        page=page,
        limit=limit,
        pages=pages,
    )
```

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_review_service.py -v`
Expected: `4 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/review_service.py backend/tests/test_review_service.py
git commit -m "feat(3b): review_service create/list + recalculate_rating (TDD)"
```

---

## Task 7: `review_service` — update_review + delete_review (TDD)

**Files:**
- Modify: `backend/app/services/review_service.py`
- Modify: `backend/tests/test_review_service.py`

- [ ] **Step 1: Append failing tests to `backend/tests/test_review_service.py`** (reuse existing helpers; add `ReviewUpdate` to the top schema import — change `from app.schemas import AppCreate, ReviewCreate` to `from app.schemas import AppCreate, ReviewCreate, ReviewUpdate`):

```python
def test_update_own_review_recalcs(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    u = _user(db_session)
    r = review_service.create_review(db_session, app.slug, u, ReviewCreate(rating=2))
    updated = review_service.update_review(db_session, r.id, u, ReviewUpdate(rating=4))
    assert updated.rating == 4
    db_session.refresh(app)
    assert app.average_rating == 4.0


def test_update_others_review_403(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    owner, other = _user(db_session, "owner"), _user(db_session, "other")
    r = review_service.create_review(db_session, app.slug, owner, ReviewCreate(rating=3))
    with pytest.raises(HTTPException) as exc:
        review_service.update_review(db_session, r.id, other, ReviewUpdate(rating=1))
    assert exc.value.status_code == 403
    assert exc.value.detail["code"] == "FORBIDDEN"


def test_update_unknown_review_404(db_session):
    u = _user(db_session)
    with pytest.raises(HTTPException) as exc:
        review_service.update_review(db_session, 999, u, ReviewUpdate(rating=1))
    assert exc.value.detail["code"] == "REVIEW_NOT_FOUND"


def test_delete_own_review_recalcs_to_zero(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    u = _user(db_session)
    r = review_service.create_review(db_session, app.slug, u, ReviewCreate(rating=5))
    review_service.delete_review(db_session, r.id, u)
    db_session.refresh(app)
    assert app.average_rating == 0.0


def test_admin_can_delete_any_review(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    owner = _user(db_session, "owner")
    r = review_service.create_review(db_session, app.slug, owner, ReviewCreate(rating=5))
    review_service.delete_review(db_session, r.id, admin)  # admin, not owner
    from app.models import Review
    assert db_session.get(Review, r.id) is None


def test_non_owner_non_admin_delete_403(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    owner, other = _user(db_session, "owner"), _user(db_session, "other")
    r = review_service.create_review(db_session, app.slug, owner, ReviewCreate(rating=5))
    with pytest.raises(HTTPException) as exc:
        review_service.delete_review(db_session, r.id, other)
    assert exc.value.status_code == 403
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_review_service.py -v -k "update or delete or admin_can or non_owner"`
Expected: `AttributeError` — `review_service` has no `update_review`.

- [ ] **Step 3: Append to `backend/app/services/review_service.py`**

```python
def update_review(db: Session, review_id: int, user: User, data: ReviewUpdate) -> Review:
    """Update the caller's own review, then recalc the app rating.

    Raises:
        HTTPException 404 REVIEW_NOT_FOUND, 403 FORBIDDEN (not the owner).
    """
    review = _review_or_404(db, review_id)
    if review.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"detail": "You can only edit your own review", "code": "FORBIDDEN"},
        )
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(review, field, value)
    db.flush()
    app = db.get(App, review.app_id)
    recalculate_rating(db, app)
    db.commit()
    db.refresh(review)
    return review


def delete_review(db: Session, review_id: int, user: User) -> None:
    """Delete a review (owner or admin), then recalc the app rating.

    Raises:
        HTTPException 404 REVIEW_NOT_FOUND, 403 FORBIDDEN (not owner and not admin).
    """
    review = _review_or_404(db, review_id)
    if review.user_id != user.id and not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"detail": "Not allowed to delete this review", "code": "FORBIDDEN"},
        )
    app_id = review.app_id
    db.delete(review)
    db.flush()
    app = db.get(App, app_id)
    recalculate_rating(db, app)
    db.commit()
```

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_review_service.py -v`
Expected: `10 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/review_service.py backend/tests/test_review_service.py
git commit -m "feat(3b): review_service update/delete with ownership + rating recalc (TDD)"
```

---

## Task 8: Review Routes (TDD)

**Files:**
- Modify: `backend/app/api/routes/reviews.py`
- Test: `backend/tests/test_reviews_routes.py`

- [ ] **Step 1: Write the failing tests — `backend/tests/test_reviews_routes.py`**

```python
def _setup(client):
    admin = client.post("/api/auth/register", json={
        "username": "admin", "email": "a@e.com", "password": "test1234"}).json()
    bob = client.post("/api/auth/register", json={
        "username": "bob", "email": "b@e.com", "password": "test1234"}).json()
    at = admin["access_token"]
    slug = client.post("/api/admin/apps", headers={"Authorization": f"Bearer {at}"},
                       json={"name": "Game"}).json()["slug"]
    client.patch(f"/api/admin/apps/{slug}", headers={"Authorization": f"Bearer {at}"},
                 json={"is_published": True})
    return at, bob["access_token"], slug


def test_post_review_requires_auth(client):
    _, _, slug = _setup(client)
    r = client.post(f"/api/reviews/{slug}", json={"rating": 5})
    assert r.status_code == 401


def test_post_and_list_reviews(client):
    _, bob, slug = _setup(client)
    pr = client.post(f"/api/reviews/{slug}", headers={"Authorization": f"Bearer {bob}"},
                     json={"rating": 4, "body": "nice"})
    assert pr.status_code == 201
    lr = client.get(f"/api/reviews/{slug}")
    assert lr.status_code == 200
    body = lr.json()
    assert body["total"] == 1
    assert body["items"][0]["rating"] == 4
    assert body["items"][0]["user"]["username"] == "bob"


def test_duplicate_review_409(client):
    _, bob, slug = _setup(client)
    client.post(f"/api/reviews/{slug}", headers={"Authorization": f"Bearer {bob}"}, json={"rating": 4})
    r = client.post(f"/api/reviews/{slug}", headers={"Authorization": f"Bearer {bob}"}, json={"rating": 2})
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "REVIEW_EXISTS"


def test_patch_own_review_and_app_rating_updates(client):
    at, bob, slug = _setup(client)
    rid = client.post(f"/api/reviews/{slug}", headers={"Authorization": f"Bearer {bob}"},
                      json={"rating": 2}).json()["id"]
    pr = client.patch(f"/api/reviews/{rid}", headers={"Authorization": f"Bearer {bob}"},
                      json={"rating": 5})
    assert pr.status_code == 200
    assert pr.json()["rating"] == 5
    detail = client.get(f"/api/apps/{slug}").json()
    assert detail["average_rating"] == 5.0


def test_delete_review_204(client):
    _, bob, slug = _setup(client)
    rid = client.post(f"/api/reviews/{slug}", headers={"Authorization": f"Bearer {bob}"},
                      json={"rating": 3}).json()["id"]
    dr = client.delete(f"/api/reviews/{rid}", headers={"Authorization": f"Bearer {bob}"})
    assert dr.status_code == 204
    assert client.get(f"/api/reviews/{slug}").json()["total"] == 0
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_reviews_routes.py -v`
Expected: failures — 404/405/401 mismatches (routes not implemented).

- [ ] **Step 3: Replace `backend/app/api/routes/reviews.py`**

```python
"""Review routes — Phase 3b."""
from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_current_user_optional
from app.database import get_db
from app.models import User
from app.schemas import PaginatedReviews, ReviewCreate, ReviewResponse, ReviewUpdate
from app.services import review_service

router = APIRouter()


@router.get("/{app_slug}", response_model=PaginatedReviews)
async def list_reviews(
    app_slug: str,
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    return review_service.list_reviews(db, app_slug, page=page, limit=limit, viewer=viewer)


@router.post("/{app_slug}", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def create_review(
    app_slug: str,
    data: ReviewCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return review_service.create_review(db, app_slug, user, data)


@router.patch("/{review_id}", response_model=ReviewResponse)
async def update_review(
    review_id: int,
    data: ReviewUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return review_service.update_review(db, review_id, user, data)


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_review(
    review_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    review_service.delete_review(db, review_id, user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
```

Note: `GET`/`POST` bind `/{app_slug}` (str) and `PATCH`/`DELETE` bind `/{review_id}` (int); they never collide because each HTTP method maps to exactly one handler.

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_reviews_routes.py -v`
Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/routes/reviews.py backend/tests/test_reviews_routes.py
git commit -m "feat(3b): review routes (list/create/update/delete) (TDD)"
```

---

## Task 9: End-to-End Verification

- [ ] **Step 1: Full test suite**

Run: `cd backend && python -m pytest tests/ -q`
Expected: all green. Prior 91 (Plan 3a) + Task1 (2) + version_service (6) + versions_routes (4) + screenshot_service (8) + screenshots_routes (4) + review_service (10) + reviews_routes (5) = **130 passed**, 0 failed.

- [ ] **Step 2: Boot server against a throwaway DB on a free port**

```powershell
cd backend
Remove-Item -ErrorAction SilentlyContinue p3b.db
$env:DATABASE_URL = "sqlite:///./p3b.db"
python -m alembic upgrade head
```
Then start uvicorn in the background (Bash tool, run_in_background=true):
`cd backend && DATABASE_URL="sqlite:///./p3b.db" python -m uvicorn app.main:app --port 8774 --log-level warning`
Poll `GET http://localhost:8774/api/health` until 200.

- [ ] **Step 3: Smoke test the 3b surface** (curl or python requests). Verify:
  1. Register admin (first user) → capture token; register `bob` → capture token.
  2. `POST /api/admin/apps` {name:"Smoke"} → 201, slug `smoke`; `PATCH /api/admin/apps/smoke` {is_published:true} → 200.
  3. `POST /api/versions/smoke` (admin, multipart: version_string=1.0.0, file=smoke.zip) → 201, file_path under `/uploads/releases/`, 64-char sha256.
  4. `POST /api/screenshots/smoke` (admin, multipart png) twice → 201, sort_order 0 then 1; `PUT /api/screenshots/smoke/reorder` {ordered_ids:[id1,id0]} → 200 reordered.
  5. `POST /api/reviews/smoke` (bob, {rating:4}) → 201; `GET /api/reviews/smoke` → total 1; `GET /api/apps/smoke` → average_rating 4.0.
  6. `POST /api/reviews/smoke` (bob again) → 409 REVIEW_EXISTS.
  7. `POST /api/versions/smoke` WITHOUT auth → 401; with bob token → 403 FORBIDDEN.
  Record actual responses.

- [ ] **Step 4: Stop server and clean up**

Stop the background uvicorn. Then:
```powershell
cd backend
Remove-Item -ErrorAction SilentlyContinue p3b.db, p3b.db-journal, p3b.db-wal
```

- [ ] **Step 5: Final status check**

Run `git status --short`. Expected clean except untracked `.claude/settings.local.json`. Do NOT commit `p3b.db`, `.pyc`, or `__pycache__`; discard any `.pyc` changes with `git checkout --`. No commit in this task unless stray intended source exists (there should be none).

---

## Self-Review

- **Spec coverage (Plan 3b §5/§6/§10):**
  - Versions: `POST /api/versions/{app_slug}` (multipart release upload + size/SHA-256) ✓ T2/T3; `PATCH /api/versions/{version_id}` ✓; `DELETE /api/versions/{version_id}` (+file cleanup) ✓.
  - Screenshots: `POST /api/screenshots/{app_slug}` (append at next sort_order) ✓ T4/T5; `PATCH /api/screenshots/{screenshot_id}` ✓; `PUT /api/screenshots/{app_slug}/reorder` ✓; `DELETE /api/screenshots/{screenshot_id}` (+file cleanup) ✓.
  - Reviews: `GET /api/reviews/{app_slug}` (paginated, with user, newest first) ✓ T6/T8; `POST` (one-per-user, 409 REVIEW_EXISTS) ✓; `PATCH` (owner-only) ✓ T7; `DELETE` (owner or admin) ✓; `recalculate_rating` wired to every review write ✓ T6/T7.
  - Error codes: `VERSION_NOT_FOUND`, `SCREENSHOT_NOT_FOUND`, `REVIEW_NOT_FOUND`, `REVIEW_EXISTS` (409), `FORBIDDEN` (403), reused `APP_NOT_FOUND`/`INVALID_FILE_TYPE`/`FILE_TOO_LARGE` ✓.
  - Service split per spec §3 (app_service near 300 lines → focused sibling services) ✓; `recalculate_rating` placed in `review_service` (its only trigger) — a deliberate, spec-§3-sanctioned refinement of §6's "in app_service" note.
- **Placeholder scan:** none — every step has full code or exact commands.
- **Type consistency:** `app_service.get_app_any(db, slug) -> App` (T1) used by version_service/screenshot_service (T2/T4); `get_app(db, slug, viewer)` reused by review_service for visibility (T6); `recalculate_rating(db, app)` defined T6, reused T7; `PaginatedReviews`/`ScreenshotReorder` defined T1, consumed by routes T5/T8; `_version_or_404`/`_screenshot_or_404`/`_review_or_404` each local to their service; multipart routes build `AppVersionCreate` from `Form` fields (T3) matching `add_version(db, slug, AppVersionCreate, upload)` (T2). Admin routes use `require_admin`; review create/update/delete use `get_current_user`; review list + create visibility uses `get_current_user_optional`/per-user `get_app`.
- **Cascade note:** deleting a version/screenshot deletes only its own row + file; deleting an App still cascades to versions/screenshots/reviews via the Phase-1 model relationships (already verified in Plan 3a).
```
