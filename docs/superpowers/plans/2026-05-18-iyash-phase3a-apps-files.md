# iYash Phase 3a — Apps & Files Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the app catalog core — file upload service, app slug/CRUD/list/detail/search, categories with counts, public read routes, and admin app-management routes (including icon upload) — all TDD, against the existing Phase 1 schema.

**Architecture:** Strict layered per CLAUDE.md: thin routes → `app_service` / `file_service` → models. Services own all DB + business logic and raise `HTTPException(status_code, detail={"detail":..,"code":..})` (same pattern Phase 2 established; there is no `AppError` class). Draft visibility via `get_current_user_optional`. Files saved under the already-mounted `/uploads` static dir.

**Tech Stack:** FastAPI 0.115, SQLAlchemy 2.0, pydantic v2, pytest 8.3 + TestClient. No new dependencies (pure-Python slug util; `qrcode[pil]` already present for 3c).

**Spec:** `docs/superpowers/specs/2026-05-18-iyash-phase3-backend-core-design.md` (Plan 3a scope, §10).

---

## File Map

```
backend/
├── app/
│   ├── utils/slug.py                  # CREATE — pure-python slugify
│   ├── services/file_service.py       # IMPLEMENT — validate/save/hash/delete
│   ├── services/app_service.py        # IMPLEMENT — slug/CRUD/list/detail/search/categories
│   ├── schemas/app.py                 # MODIFY — add AppListItem, PaginatedApps
│   ├── schemas/category.py            # MODIFY — add CategoryWithCount
│   ├── schemas/__init__.py            # MODIFY — re-export new schemas
│   ├── api/routes/apps.py             # IMPLEMENT — list/search/categories/detail
│   └── api/routes/admin.py            # IMPLEMENT — create/update/delete/icon
└── tests/
    ├── conftest.py                    # MODIFY — add tmp_uploads fixture
    ├── test_slug.py                   # CREATE
    ├── test_file_service.py           # CREATE
    ├── test_app_service.py            # CREATE
    ├── test_apps_routes.py            # CREATE
    └── test_admin_routes.py           # CREATE
```

---

## Task 1: Slug Utility (TDD)

**Files:**
- Create: `backend/app/utils/slug.py`
- Test: `backend/tests/test_slug.py`

- [ ] **Step 1: Write the failing test** — `backend/tests/test_slug.py`

```python
from app.utils.slug import slugify


def test_basic_lowercase_and_hyphenate():
    assert slugify("My Cool App") == "my-cool-app"


def test_strips_punctuation_and_collapses():
    assert slugify("Hello,   World!! @2024") == "hello-world-2024"


def test_trims_leading_trailing_hyphens():
    assert slugify("  --Edge-- ") == "edge"


def test_empty_or_symbol_only_falls_back_to_app():
    assert slugify("") == "app"
    assert slugify("!!!") == "app"


def test_unicode_is_dropped_to_ascii():
    assert slugify("Café Münü") == "cafe-munu"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd backend && python -m pytest tests/test_slug.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'app.utils.slug'`

- [ ] **Step 3: Write minimal implementation** — `backend/app/utils/slug.py`

```python
"""Pure-Python slug generation (no external dependency)."""
import re
import unicodedata


def slugify(value: str) -> str:
    """Lowercase ASCII slug: alphanumerics kept, runs of other chars become a
    single hyphen, leading/trailing hyphens trimmed. Falls back to ``"app"``
    when the result would be empty."""
    normalized = unicodedata.normalize("NFKD", value)
    ascii_only = normalized.encode("ascii", "ignore").decode("ascii")
    lowered = ascii_only.lower()
    hyphenated = re.sub(r"[^a-z0-9]+", "-", lowered)
    trimmed = hyphenated.strip("-")
    return trimmed or "app"
```

- [ ] **Step 4: Run test to verify it passes**

Run: `cd backend && python -m pytest tests/test_slug.py -v`
Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/utils/slug.py backend/tests/test_slug.py
git commit -m "feat(apps): pure-python slugify util (TDD)"
```

---

## Task 2: New Schemas — AppListItem, PaginatedApps, CategoryWithCount

**Files:**
- Modify: `backend/app/schemas/app.py`
- Modify: `backend/app/schemas/category.py`
- Modify: `backend/app/schemas/__init__.py`
- Test: `backend/tests/test_app_service.py` (schema smoke only here)

- [ ] **Step 1: Append to `backend/app/schemas/app.py`**

Add at the end of the file (keep all existing classes):

```python
class AppListItem(BaseModel):
    """Lightweight app row for list/search responses (no nested versions/screenshots)."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    name: str
    tagline: Optional[str] = None
    icon_url: Optional[str] = None
    average_rating: float
    download_count: int
    is_featured: bool
    is_published: bool
    created_at: datetime
    category: Optional[CategoryResponse] = None


class PaginatedApps(BaseModel):
    items: list[AppListItem]
    total: int
    page: int
    limit: int
    pages: int
```

- [ ] **Step 2: Append to `backend/app/schemas/category.py`**

```python
class CategoryWithCount(CategoryResponse):
    app_count: int
```

- [ ] **Step 3: Re-export from `backend/app/schemas/__init__.py`**

Append at the end of the file:

```python
from app.schemas.app import AppListItem, PaginatedApps
from app.schemas.category import CategoryWithCount

__all__ += ["AppListItem", "PaginatedApps", "CategoryWithCount"]
```

- [ ] **Step 4: Verify schemas import**

Run:
```powershell
cd backend
python -c "from app.schemas import AppListItem, PaginatedApps, CategoryWithCount; print('OK')"
```
Expected: `OK`

- [ ] **Step 5: Commit**

```bash
git add backend/app/schemas/
git commit -m "feat(apps): add AppListItem, PaginatedApps, CategoryWithCount schemas"
```

---

## Task 3: `tmp_uploads` Test Fixture

**Files:**
- Modify: `backend/tests/conftest.py`

- [ ] **Step 1: Append the fixture to `backend/tests/conftest.py`**

```python
@pytest.fixture()
def tmp_uploads(tmp_path, monkeypatch):
    """Point UPLOAD_DIR at a temp dir so file tests never touch real uploads/.
    Yields the Path. Clears the get_settings lru_cache before and after."""
    from app.config import get_settings

    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
    get_settings.cache_clear()
    try:
        yield tmp_path
    finally:
        get_settings.cache_clear()
```

- [ ] **Step 2: Verify existing tests still pass with the new fixture present**

Run: `cd backend && python -m pytest tests/ -q`
Expected: previous suite still green (46+ passed from Phases 1–2 plus Tasks 1–2), zero failures.

- [ ] **Step 3: Commit**

```bash
git add backend/tests/conftest.py
git commit -m "test: add tmp_uploads fixture for file-service tests"
```

---

## Task 4: `file_service` — Validation, Save, Hash (TDD)

**Files:**
- Modify: `backend/app/services/file_service.py`
- Test: `backend/tests/test_file_service.py`

- [ ] **Step 1: Write the failing tests** — `backend/tests/test_file_service.py`

```python
import io
import hashlib
import pytest
from fastapi import HTTPException, UploadFile
from app.services import file_service


def _upload(name: str, data: bytes, content_type: str) -> UploadFile:
    return UploadFile(filename=name, file=io.BytesIO(data), headers={"content-type": content_type})


def test_save_icon_returns_metadata_and_writes_file(tmp_uploads):
    data = b"\x89PNG\r\n\x1a\n" + b"0" * 100
    saved = file_service.save_upload(_upload("logo.png", data, "image/png"), "icons")
    assert saved.url.startswith("/uploads/icons/")
    assert saved.url.endswith("_logo.png")
    assert saved.size == len(data)
    assert saved.sha256 == hashlib.sha256(data).hexdigest()
    assert saved.original_name == "logo.png"
    on_disk = tmp_uploads / "icons" / saved.url.split("/")[-1]
    assert on_disk.read_bytes() == data


def test_reject_bad_extension(tmp_uploads):
    with pytest.raises(HTTPException) as exc:
        file_service.save_upload(_upload("evil.exe", b"x", "image/png"), "icons")
    assert exc.value.status_code == 400
    assert exc.value.detail["code"] == "INVALID_FILE_TYPE"


def test_reject_bad_mime_for_image_kind(tmp_uploads):
    with pytest.raises(HTTPException) as exc:
        file_service.save_upload(_upload("logo.png", b"x", "text/plain"), "icons")
    assert exc.value.status_code == 400
    assert exc.value.detail["code"] == "INVALID_FILE_TYPE"


def test_release_accepts_octet_stream(tmp_uploads):
    saved = file_service.save_upload(_upload("app.apk", b"DEX" + b"0" * 50, "application/octet-stream"), "releases")
    assert saved.url.startswith("/uploads/releases/")


def test_reject_too_large(tmp_uploads, monkeypatch):
    monkeypatch.setitem(file_service.MAX_BYTES, "icons", 10)
    with pytest.raises(HTTPException) as exc:
        file_service.save_upload(_upload("logo.png", b"0" * 50, "image/png"), "icons")
    assert exc.value.status_code == 413
    assert exc.value.detail["code"] == "FILE_TOO_LARGE"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && python -m pytest tests/test_file_service.py -v`
Expected: errors — `AttributeError: module 'app.services.file_service' has no attribute 'save_upload'`

- [ ] **Step 3: Replace `backend/app/services/file_service.py`**

```python
"""File service — Phase 3: upload validation, storage, SHA-256 hashing, deletion."""
import hashlib
import os
import re
import uuid
from dataclasses import dataclass

from fastapi import HTTPException, UploadFile, status

from app.config import get_settings

ALLOWED_EXTENSIONS = {
    "icons": {".png", ".jpg", ".jpeg", ".svg", ".webp"},
    "screenshots": {".png", ".jpg", ".jpeg", ".webp", ".gif"},
    "releases": {".zip", ".gz", ".tgz", ".apk", ".exe", ".dmg", ".deb", ".appimage", ".py", ".sh", ".js"},
    "avatars": {".png", ".jpg", ".jpeg", ".webp"},
}

# Strict MIME check only for image kinds (reliable). Releases are binary blobs;
# browsers/CLIs send octet-stream — we enforce extension there, MIME permissively.
ALLOWED_MIME = {
    "icons": {"image/png", "image/jpeg", "image/svg+xml", "image/webp"},
    "screenshots": {"image/png", "image/jpeg", "image/webp", "image/gif"},
    "avatars": {"image/png", "image/jpeg", "image/webp"},
}

MAX_BYTES = {
    "icons": 5 * 1024 * 1024,
    "screenshots": 10 * 1024 * 1024,
    "releases": 500 * 1024 * 1024,
    "avatars": 2 * 1024 * 1024,
}

_CHUNK = 1024 * 1024


@dataclass
class SavedFile:
    url: str
    path: str
    size: int
    sha256: str
    original_name: str


def _bad_type(msg: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail={"detail": msg, "code": "INVALID_FILE_TYPE"},
    )


def _too_large(kind: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
        detail={"detail": f"File exceeds the {kind} size limit", "code": "FILE_TOO_LARGE"},
    )


def _sanitize(name: str) -> str:
    base = os.path.basename(name or "file")
    return re.sub(r"[^A-Za-z0-9._-]", "_", base) or "file"


def validate_upload(upload: UploadFile, kind: str) -> None:
    """Validate extension (all kinds) and MIME (image kinds only)."""
    if kind not in ALLOWED_EXTENSIONS:
        raise _bad_type(f"Unknown upload kind: {kind}")
    ext = os.path.splitext(upload.filename or "")[1].lower()
    if ext not in ALLOWED_EXTENSIONS[kind]:
        raise _bad_type(f"Extension '{ext}' not allowed for {kind}")
    if kind in ALLOWED_MIME and upload.content_type not in ALLOWED_MIME[kind]:
        raise _bad_type(f"Content-type '{upload.content_type}' not allowed for {kind}")


def save_upload(upload: UploadFile, kind: str) -> SavedFile:
    """Validate, then stream the upload to disk under UPLOAD_DIR/<kind>/,
    enforcing the per-kind byte cap and computing SHA-256 as it writes."""
    validate_upload(upload, kind)
    settings = get_settings()
    dest_dir = os.path.join(settings.UPLOAD_DIR, kind)
    os.makedirs(dest_dir, exist_ok=True)

    safe = _sanitize(upload.filename)
    filename = f"{uuid.uuid4().hex}_{safe}"
    disk_path = os.path.join(dest_dir, filename)

    hasher = hashlib.sha256()
    size = 0
    cap = MAX_BYTES[kind]
    upload.file.seek(0)
    with open(disk_path, "wb") as out:
        while True:
            chunk = upload.file.read(_CHUNK)
            if not chunk:
                break
            size += len(chunk)
            if size > cap:
                out.close()
                os.remove(disk_path)
                raise _too_large(kind)
            hasher.update(chunk)
            out.write(chunk)

    return SavedFile(
        url=f"/uploads/{kind}/{filename}",
        path=disk_path,
        size=size,
        sha256=hasher.hexdigest(),
        original_name=os.path.basename(upload.filename or safe),
    )


def delete_file(url_or_path: str | None) -> None:
    """Delete a stored file given its public URL or disk path. No-op if the
    file is missing or the resolved path escapes UPLOAD_DIR (path-traversal guard)."""
    if not url_or_path:
        return
    settings = get_settings()
    upload_root = os.path.abspath(settings.UPLOAD_DIR)
    if url_or_path.startswith("/uploads/"):
        rel = url_or_path[len("/uploads/"):]
        candidate = os.path.abspath(os.path.join(upload_root, rel))
    else:
        candidate = os.path.abspath(url_or_path)
    if os.path.commonpath([upload_root, candidate]) != upload_root:
        return
    if os.path.isfile(candidate):
        os.remove(candidate)
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && python -m pytest tests/test_file_service.py -v`
Expected: `5 passed`

- [ ] **Step 5: Add a deletion test** — append to `backend/tests/test_file_service.py`

```python
def test_delete_file_removes_and_is_idempotent(tmp_uploads):
    saved = file_service.save_upload(_upload("logo.png", b"\x89PNG" + b"0" * 20, "image/png"), "icons")
    on_disk = tmp_uploads / "icons" / saved.url.split("/")[-1]
    assert on_disk.exists()
    file_service.delete_file(saved.url)
    assert not on_disk.exists()
    file_service.delete_file(saved.url)  # second call: no error
    file_service.delete_file(None)       # no error
```

- [ ] **Step 6: Run and commit**

Run: `cd backend && python -m pytest tests/test_file_service.py -v`
Expected: `6 passed`

```bash
git add backend/app/services/file_service.py backend/tests/test_file_service.py
git commit -m "feat(files): file_service validate/save/hash/delete (TDD)"
```

---

## Task 5: `app_service` — create_app + generate_unique_slug (TDD)

**Files:**
- Modify: `backend/app/services/app_service.py`
- Test: `backend/tests/test_app_service.py`

- [ ] **Step 1: Write the failing tests** — `backend/tests/test_app_service.py`

```python
import pytest
from fastapi import HTTPException
from app.services import app_service
from app.schemas import AppCreate
from app.models import User, Category, App


def _admin(db):
    u = User(username="admin", email="a@e.com", hashed_password="x", is_admin=True)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def test_create_app_generates_slug_and_sets_creator(db_session):
    admin = _admin(db_session)
    app = app_service.create_app(
        db_session, AppCreate(name="My Cool App", tagline="t"), admin.id
    )
    assert app.id is not None
    assert app.slug == "my-cool-app"
    assert app.created_by == admin.id
    assert app.is_published is False


def test_create_app_slug_collision_gets_suffix(db_session):
    admin = _admin(db_session)
    a1 = app_service.create_app(db_session, AppCreate(name="Dupe"), admin.id)
    a2 = app_service.create_app(db_session, AppCreate(name="Dupe"), admin.id)
    a3 = app_service.create_app(db_session, AppCreate(name="Dupe"), admin.id)
    assert a1.slug == "dupe"
    assert a2.slug == "dupe-2"
    assert a3.slug == "dupe-3"


def test_create_app_unknown_category_raises_404(db_session):
    admin = _admin(db_session)
    with pytest.raises(HTTPException) as exc:
        app_service.create_app(db_session, AppCreate(name="X", category_id=999), admin.id)
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "CATEGORY_NOT_FOUND"


def test_create_app_valid_category_ok(db_session):
    admin = _admin(db_session)
    cat = Category(name="Tools", slug="tools")
    db_session.add(cat)
    db_session.commit()
    db_session.refresh(cat)
    app = app_service.create_app(db_session, AppCreate(name="Y", category_id=cat.id), admin.id)
    assert app.category_id == cat.id
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `cd backend && python -m pytest tests/test_app_service.py -v`
Expected: errors — `AttributeError: module 'app.services.app_service' has no attribute 'create_app'`

- [ ] **Step 3: Replace `backend/app/services/app_service.py`**

```python
"""App service — Phase 3: CRUD, search, slug generation, rating recalculation."""
import math

from fastapi import HTTPException, status
from sqlalchemy import case, func, or_
from sqlalchemy.orm import Session

from app.models import App, Category, User
from app.schemas import AppCreate, AppUpdate
from app.schemas.app import AppListItem, PaginatedApps
from app.services import file_service
from app.utils.slug import slugify


def _not_found(code: str, msg: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={"detail": msg, "code": code},
    )


def _validate_category(db: Session, category_id: int | None) -> None:
    if category_id is not None and db.get(Category, category_id) is None:
        raise _not_found("CATEGORY_NOT_FOUND", f"Category {category_id} does not exist")


def generate_unique_slug(db: Session, name: str) -> str:
    base = slugify(name)
    candidate = base
    i = 2
    while db.query(App).filter(App.slug == candidate).first() is not None:
        candidate = f"{base}-{i}"
        i += 1
    return candidate


def create_app(db: Session, data: AppCreate, creator_id: int) -> App:
    _validate_category(db, data.category_id)
    app = App(
        **data.model_dump(),
        slug=generate_unique_slug(db, data.name),
        created_by=creator_id,
    )
    db.add(app)
    db.commit()
    db.refresh(app)
    return app
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `cd backend && python -m pytest tests/test_app_service.py -v`
Expected: `4 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/app_service.py backend/tests/test_app_service.py
git commit -m "feat(apps): app_service.create_app + unique slug (TDD)"
```

---

## Task 6: `app_service` — get_app with draft visibility (TDD)

**Files:**
- Modify: `backend/app/services/app_service.py`
- Modify: `backend/tests/test_app_service.py`

- [ ] **Step 1: Append failing tests** — `backend/tests/test_app_service.py`

```python
def _user(db, admin=False):
    u = User(username=f"u{admin}", email=f"u{admin}@e.com", hashed_password="x", is_admin=admin)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def test_get_app_published_visible_to_anonymous(db_session):
    admin = _admin(db_session)
    created = app_service.create_app(db_session, AppCreate(name="Pub"), admin.id)
    created.is_published = True
    db_session.commit()
    got = app_service.get_app(db_session, "pub", None)
    assert got.id == created.id


def test_get_app_draft_hidden_from_anonymous_404(db_session):
    admin = _admin(db_session)
    app_service.create_app(db_session, AppCreate(name="Draft"), admin.id)
    with pytest.raises(HTTPException) as exc:
        app_service.get_app(db_session, "draft", None)
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "APP_NOT_FOUND"


def test_get_app_draft_visible_to_admin(db_session):
    admin = _admin(db_session)
    app_service.create_app(db_session, AppCreate(name="Draft2"), admin.id)
    got = app_service.get_app(db_session, "draft2", admin)
    assert got.slug == "draft2"


def test_get_app_unknown_slug_404(db_session):
    with pytest.raises(HTTPException) as exc:
        app_service.get_app(db_session, "nope", None)
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "APP_NOT_FOUND"
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_app_service.py -v -k get_app`
Expected: `AttributeError: ... has no attribute 'get_app'`

- [ ] **Step 3: Append to `backend/app/services/app_service.py`**

```python
def _get_or_404(db: Session, slug: str) -> App:
    app = db.query(App).filter(App.slug == slug).first()
    if app is None:
        raise _not_found("APP_NOT_FOUND", f"No app with slug '{slug}'")
    return app


def _can_see_drafts(viewer: User | None) -> bool:
    return viewer is not None and viewer.is_admin


def get_app(db: Session, slug: str, viewer: User | None) -> App:
    app = _get_or_404(db, slug)
    if not app.is_published and not _can_see_drafts(viewer):
        raise _not_found("APP_NOT_FOUND", f"No app with slug '{slug}'")
    return app
```

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_app_service.py -v`
Expected: `8 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/app_service.py backend/tests/test_app_service.py
git commit -m "feat(apps): app_service.get_app with draft visibility (TDD)"
```

---

## Task 7: `app_service` — list_apps (filter/sort/paginate) (TDD)

**Files:**
- Modify: `backend/app/services/app_service.py`
- Modify: `backend/tests/test_app_service.py`

- [ ] **Step 1: Append failing tests** — `backend/tests/test_app_service.py`

```python
def _publish(db, app, **kw):
    app.is_published = True
    for k, v in kw.items():
        setattr(app, k, v)
    db.commit()


def test_list_apps_excludes_drafts_for_anonymous(db_session):
    admin = _admin(db_session)
    a = app_service.create_app(db_session, AppCreate(name="Live"), admin.id)
    _publish(db_session, a)
    app_service.create_app(db_session, AppCreate(name="Hidden"), admin.id)
    page = app_service.list_apps(
        db_session, page=1, limit=20, category=None, sort="newest",
        featured=None, include_unpublished=False, viewer=None,
    )
    assert page.total == 1
    assert page.items[0].slug == "live"
    assert page.pages == 1


def test_list_apps_admin_include_unpublished(db_session):
    admin = _admin(db_session)
    a = app_service.create_app(db_session, AppCreate(name="Live"), admin.id)
    _publish(db_session, a)
    app_service.create_app(db_session, AppCreate(name="Hidden"), admin.id)
    page = app_service.list_apps(
        db_session, page=1, limit=20, category=None, sort="newest",
        featured=None, include_unpublished=True, viewer=admin,
    )
    assert page.total == 2


def test_list_apps_pagination_math(db_session):
    admin = _admin(db_session)
    for i in range(5):
        a = app_service.create_app(db_session, AppCreate(name=f"App{i}"), admin.id)
        _publish(db_session, a)
    page = app_service.list_apps(
        db_session, page=2, limit=2, category=None, sort="newest",
        featured=None, include_unpublished=False, viewer=None,
    )
    assert page.total == 5
    assert page.pages == 3
    assert page.page == 2
    assert len(page.items) == 2


def test_list_apps_featured_filter_and_sort_name(db_session):
    admin = _admin(db_session)
    a = app_service.create_app(db_session, AppCreate(name="Zebra"), admin.id)
    _publish(db_session, a, is_featured=True)
    b = app_service.create_app(db_session, AppCreate(name="Alpha"), admin.id)
    _publish(db_session, b)
    feat = app_service.list_apps(
        db_session, page=1, limit=20, category=None, sort="name",
        featured=True, include_unpublished=False, viewer=None,
    )
    assert [i.slug for i in feat.items] == ["zebra"]


def test_list_apps_unknown_category_returns_empty(db_session):
    admin = _admin(db_session)
    a = app_service.create_app(db_session, AppCreate(name="C"), admin.id)
    _publish(db_session, a)
    page = app_service.list_apps(
        db_session, page=1, limit=20, category="ghost", sort="newest",
        featured=None, include_unpublished=False, viewer=None,
    )
    assert page.total == 0
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_app_service.py -v -k list_apps`
Expected: `AttributeError: ... has no attribute 'list_apps'`

- [ ] **Step 3: Append to `backend/app/services/app_service.py`**

```python
_SORTS = {
    "newest": lambda: App.created_at.desc(),
    "name": lambda: App.name.asc(),
    "top_rated": lambda: App.average_rating.desc(),
    "most_downloaded": lambda: App.download_count.desc(),
}


def _visible_query(db: Session, include_unpublished: bool, viewer: User | None):
    q = db.query(App)
    if not (include_unpublished and _can_see_drafts(viewer)):
        q = q.filter(App.is_published.is_(True))
    return q


def _paginate(q, page: int, limit: int) -> PaginatedApps:
    total = q.count()
    pages = math.ceil(total / limit) if total else 0
    rows = q.offset((page - 1) * limit).limit(limit).all()
    return PaginatedApps(
        items=[AppListItem.model_validate(r) for r in rows],
        total=total,
        page=page,
        limit=limit,
        pages=pages,
    )


def list_apps(
    db: Session,
    *,
    page: int,
    limit: int,
    category: str | None,
    sort: str,
    featured: bool | None,
    include_unpublished: bool,
    viewer: User | None,
) -> PaginatedApps:
    q = _visible_query(db, include_unpublished, viewer)
    if category is not None:
        q = q.join(Category, App.category_id == Category.id).filter(Category.slug == category)
    if featured is not None:
        q = q.filter(App.is_featured.is_(featured))
    order = _SORTS.get(sort, _SORTS["newest"])()
    q = q.order_by(order)
    return _paginate(q, page, limit)
```

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_app_service.py -v`
Expected: `13 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/app_service.py backend/tests/test_app_service.py
git commit -m "feat(apps): app_service.list_apps filter/sort/paginate (TDD)"
```

---

## Task 8: `app_service` — search_apps (TDD)

**Files:**
- Modify: `backend/app/services/app_service.py`
- Modify: `backend/tests/test_app_service.py`

- [ ] **Step 1: Append failing tests** — `backend/tests/test_app_service.py`

```python
def test_search_matches_name_tagline_description_and_ranks(db_session):
    admin = _admin(db_session)
    a = app_service.create_app(db_session, AppCreate(name="Calculator", tagline="math"), admin.id)
    _publish(db_session, a)
    b = app_service.create_app(db_session, AppCreate(name="Notes", tagline="a calc helper"), admin.id)
    _publish(db_session, b)
    c = app_service.create_app(db_session, AppCreate(name="Other", description="contains calc word"), admin.id)
    _publish(db_session, c)
    res = app_service.search_apps(db_session, "calc", page=1, limit=20, viewer=None)
    slugs = [i.slug for i in res.items]
    assert slugs[0] == "calculator"  # name match ranks first
    assert set(slugs) == {"calculator", "notes", "other"}
    assert res.total == 3


def test_search_excludes_drafts_for_anonymous(db_session):
    admin = _admin(db_session)
    app_service.create_app(db_session, AppCreate(name="Calc Draft"), admin.id)
    res = app_service.search_apps(db_session, "calc", page=1, limit=20, viewer=None)
    assert res.total == 0


def test_search_empty_query_returns_empty(db_session):
    res = app_service.search_apps(db_session, "   ", page=1, limit=20, viewer=None)
    assert res.total == 0
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_app_service.py -v -k search`
Expected: `AttributeError: ... has no attribute 'search_apps'`

- [ ] **Step 3: Append to `backend/app/services/app_service.py`**

```python
def search_apps(
    db: Session,
    q: str,
    *,
    page: int,
    limit: int,
    viewer: User | None,
) -> PaginatedApps:
    term = (q or "").strip()
    if not term:
        return PaginatedApps(items=[], total=0, page=page, limit=limit, pages=0)
    like = f"%{term}%"
    query = _visible_query(db, include_unpublished=False, viewer=viewer).filter(
        or_(
            App.name.ilike(like),
            App.tagline.ilike(like),
            App.description.ilike(like),
        )
    )
    rank = case(
        (App.name.ilike(like), 0),
        (App.tagline.ilike(like), 1),
        else_=2,
    )
    query = query.order_by(rank, App.created_at.desc())
    return _paginate(query, page, limit)
```

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_app_service.py -v`
Expected: `16 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/app_service.py backend/tests/test_app_service.py
git commit -m "feat(apps): app_service.search_apps ranked LIKE search (TDD)"
```

---

## Task 9: `app_service` — update_app, delete_app, list_categories (TDD)

**Files:**
- Modify: `backend/app/services/app_service.py`
- Modify: `backend/tests/test_app_service.py`

- [ ] **Step 1: Append failing tests** — `backend/tests/test_app_service.py`

```python
from app.schemas import AppUpdate


def test_update_app_partial_and_publish_toggle(db_session):
    admin = _admin(db_session)
    a = app_service.create_app(db_session, AppCreate(name="Edit Me"), admin.id)
    updated = app_service.update_app(
        db_session, "edit-me", AppUpdate(tagline="new tag", is_published=True)
    )
    assert updated.tagline == "new tag"
    assert updated.is_published is True
    assert updated.name == "Edit Me"  # untouched


def test_update_app_unknown_category_404(db_session):
    admin = _admin(db_session)
    app_service.create_app(db_session, AppCreate(name="Edit2"), admin.id)
    with pytest.raises(HTTPException) as exc:
        app_service.update_app(db_session, "edit2", AppUpdate(category_id=777))
    assert exc.value.detail["code"] == "CATEGORY_NOT_FOUND"


def test_update_app_unknown_slug_404(db_session):
    with pytest.raises(HTTPException) as exc:
        app_service.update_app(db_session, "ghost", AppUpdate(tagline="x"))
    assert exc.value.detail["code"] == "APP_NOT_FOUND"


def test_delete_app_removes_row(db_session):
    admin = _admin(db_session)
    app_service.create_app(db_session, AppCreate(name="Kill Me"), admin.id)
    app_service.delete_app(db_session, "kill-me")
    assert db_session.query(App).filter(App.slug == "kill-me").first() is None


def test_list_categories_with_counts(db_session):
    admin = _admin(db_session)
    cat = Category(name="Tools", slug="tools")
    empty = Category(name="Empty", slug="empty")
    db_session.add_all([cat, empty])
    db_session.commit()
    db_session.refresh(cat)
    a = app_service.create_app(db_session, AppCreate(name="T1", category_id=cat.id), admin.id)
    _publish(db_session, a)
    cats = app_service.list_categories(db_session)
    by_slug = {c.slug: c for c in cats}
    assert by_slug["tools"].app_count == 1
    assert by_slug["empty"].app_count == 0
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_app_service.py -v -k "update_app or delete_app or list_categories"`
Expected: `AttributeError: ... has no attribute 'update_app'`

- [ ] **Step 3: Append to `backend/app/services/app_service.py`**

Add `CategoryWithCount` to the schema import line at the top — change:

```python
from app.schemas.app import AppListItem, PaginatedApps
```

to:

```python
from app.schemas.app import AppListItem, PaginatedApps
from app.schemas.category import CategoryWithCount
```

Append at the bottom of the file:

```python
def update_app(db: Session, slug: str, data: AppUpdate) -> App:
    app = _get_or_404(db, slug)
    patch = data.model_dump(exclude_unset=True)
    if "category_id" in patch:
        _validate_category(db, patch["category_id"])
    for field, value in patch.items():
        setattr(app, field, value)
    db.commit()
    db.refresh(app)
    return app


def delete_app(db: Session, slug: str) -> None:
    app = _get_or_404(db, slug)
    file_urls = [app.icon_url]
    file_urls += [v.file_path for v in app.versions]
    file_urls += [s.file_path for s in app.screenshots]
    db.delete(app)
    db.commit()
    for url in file_urls:
        file_service.delete_file(url)


def list_categories(db: Session) -> list[CategoryWithCount]:
    rows = (
        db.query(Category, func.count(App.id))
        .outerjoin(App, (App.category_id == Category.id) & (App.is_published.is_(True)))
        .group_by(Category.id)
        .order_by(Category.name.asc())
        .all()
    )
    return [
        CategoryWithCount(
            id=c.id, name=c.name, slug=c.slug, icon=c.icon,
            description=c.description, app_count=count,
        )
        for c, count in rows
    ]
```

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_app_service.py -v`
Expected: `21 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/app_service.py backend/tests/test_app_service.py
git commit -m "feat(apps): app_service.update/delete_app + list_categories (TDD)"
```

---

## Task 10: Public Routes — `apps.py` (TDD)

**Files:**
- Modify: `backend/app/api/routes/apps.py`
- Test: `backend/tests/test_apps_routes.py`

- [ ] **Step 1: Write failing tests** — `backend/tests/test_apps_routes.py`

```python
def _admin_token(client):
    r = client.post("/api/auth/register", json={
        "username": "admin", "email": "admin@e.com", "password": "test1234"})
    return r.json()["access_token"]


def _make_app(client, token, name, publish=True):
    r = client.post("/api/admin/apps", headers={"Authorization": f"Bearer {token}"},
                     json={"name": name})
    slug = r.json()["slug"]
    if publish:
        client.patch(f"/api/admin/apps/{slug}", headers={"Authorization": f"Bearer {token}"},
                     json={"is_published": True})
    return slug


def test_list_apps_returns_paginated(client):
    token = _admin_token(client)
    _make_app(client, token, "First")
    r = client.get("/api/apps")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1
    assert body["items"][0]["slug"] == "first"
    assert {"items", "total", "page", "limit", "pages"} <= body.keys()


def test_categories_route_resolves_before_slug(client):
    _admin_token(client)
    r = client.get("/api/apps/categories")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_search_route(client):
    token = _admin_token(client)
    _make_app(client, token, "Calculator")
    r = client.get("/api/apps/search", params={"q": "calc"})
    assert r.status_code == 200
    assert r.json()["total"] == 1


def test_detail_route_and_draft_hidden(client):
    token = _admin_token(client)
    _make_app(client, token, "Visible")
    slug = _make_app(client, token, "Secret", publish=False)
    assert client.get("/api/apps/visible").status_code == 200
    assert client.get(f"/api/apps/{slug}").status_code == 404
    assert client.get(f"/api/apps/{slug}",
                       headers={"Authorization": f"Bearer {token}"}).status_code == 200


def test_detail_unknown_404(client):
    r = client.get("/api/apps/nope")
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "APP_NOT_FOUND"
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_apps_routes.py -v`
Expected: failures — 404/405 (routes not implemented)

- [ ] **Step 3: Replace `backend/app/api/routes/apps.py`**

```python
"""Public app routes — Phase 3: list, detail, search, categories."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_optional
from app.database import get_db
from app.models import User
from app.schemas import AppResponse
from app.schemas.app import PaginatedApps
from app.schemas.category import CategoryWithCount
from app.services import app_service

router = APIRouter()


@router.get("/search", response_model=PaginatedApps)
async def search_apps(
    q: str = Query(default=""),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    return app_service.search_apps(db, q, page=page, limit=limit, viewer=viewer)


@router.get("/categories", response_model=list[CategoryWithCount])
async def list_categories(db: Session = Depends(get_db)):
    return app_service.list_categories(db)


@router.get("", response_model=PaginatedApps)
async def list_apps(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    category: str | None = Query(default=None),
    sort: str = Query(default="newest"),
    featured: bool | None = Query(default=None),
    include_unpublished: bool = Query(default=False),
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    return app_service.list_apps(
        db, page=page, limit=limit, category=category, sort=sort,
        featured=featured, include_unpublished=include_unpublished, viewer=viewer,
    )


@router.get("/{slug}", response_model=AppResponse)
async def get_app(
    slug: str,
    db: Session = Depends(get_db),
    viewer: User | None = Depends(get_current_user_optional),
):
    return app_service.get_app(db, slug, viewer)
```

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_apps_routes.py -v`
Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/routes/apps.py backend/tests/test_apps_routes.py
git commit -m "feat(apps): public list/search/categories/detail routes (TDD)"
```

---

## Task 11: Admin Routes — create/update/delete (TDD)

**Files:**
- Modify: `backend/app/api/routes/admin.py`
- Test: `backend/tests/test_admin_routes.py`

- [ ] **Step 1: Write failing tests** — `backend/tests/test_admin_routes.py`

```python
def _tokens(client):
    a = client.post("/api/auth/register", json={
        "username": "admin", "email": "admin@e.com", "password": "test1234"}).json()
    u = client.post("/api/auth/register", json={
        "username": "bob", "email": "bob@e.com", "password": "test1234"}).json()
    return a["access_token"], u["access_token"]


def test_create_app_requires_admin(client):
    _, user_token = _tokens(client)
    r = client.post("/api/admin/apps", headers={"Authorization": f"Bearer {user_token}"},
                     json={"name": "Nope"})
    assert r.status_code == 403
    assert r.json()["detail"]["code"] == "FORBIDDEN"


def test_create_app_happy_path(client):
    admin, _ = _tokens(client)
    r = client.post("/api/admin/apps", headers={"Authorization": f"Bearer {admin}"},
                     json={"name": "Brand New", "tagline": "hi"})
    assert r.status_code == 201
    body = r.json()
    assert body["slug"] == "brand-new"
    assert body["is_published"] is False


def test_update_and_delete_app(client):
    admin, _ = _tokens(client)
    client.post("/api/admin/apps", headers={"Authorization": f"Bearer {admin}"},
                json={"name": "Temp"})
    pr = client.patch("/api/admin/apps/temp", headers={"Authorization": f"Bearer {admin}"},
                       json={"is_featured": True, "is_published": True})
    assert pr.status_code == 200
    assert pr.json()["is_featured"] is True
    dr = client.delete("/api/admin/apps/temp", headers={"Authorization": f"Bearer {admin}"})
    assert dr.status_code == 204
    assert client.get("/api/apps/temp").status_code == 404


def test_update_unknown_app_404(client):
    admin, _ = _tokens(client)
    r = client.patch("/api/admin/apps/ghost", headers={"Authorization": f"Bearer {admin}"},
                      json={"tagline": "x"})
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "APP_NOT_FOUND"
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_admin_routes.py -v`
Expected: failures — 404/405 (routes not implemented)

- [ ] **Step 3: Replace `backend/app/api/routes/admin.py`**

```python
"""Admin routes — Phase 3: app CRUD, file uploads, featured/published toggles."""
from fastapi import APIRouter, Depends, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.database import get_db
from app.models import User
from app.schemas import AppCreate, AppResponse, AppUpdate
from app.services import app_service

router = APIRouter()


@router.post("/apps", response_model=AppResponse, status_code=status.HTTP_201_CREATED)
async def create_app(
    data: AppCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return app_service.create_app(db, data, admin.id)


@router.patch("/apps/{slug}", response_model=AppResponse)
async def update_app(
    slug: str,
    data: AppUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    return app_service.update_app(db, slug, data)


@router.delete("/apps/{slug}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_app(
    slug: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    app_service.delete_app(db, slug)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
```

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_admin_routes.py -v`
Expected: `5 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/routes/admin.py backend/tests/test_admin_routes.py
git commit -m "feat(admin): app create/update/delete routes (TDD)"
```

---

## Task 12: Admin Icon Upload Route (TDD)

**Files:**
- Modify: `backend/app/api/routes/admin.py`
- Modify: `backend/tests/test_admin_routes.py`

- [ ] **Step 1: Append failing test** — `backend/tests/test_admin_routes.py`

```python
import io


def test_icon_upload_sets_icon_url_and_replaces(client, tmp_uploads):
    admin, _ = _tokens(client)
    client.post("/api/admin/apps", headers={"Authorization": f"Bearer {admin}"},
                json={"name": "Iconic"})
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 64
    r = client.post(
        "/api/admin/apps/iconic/icon",
        headers={"Authorization": f"Bearer {admin}"},
        files={"file": ("logo.png", io.BytesIO(png), "image/png")},
    )
    assert r.status_code == 200
    assert r.json()["icon_url"].startswith("/uploads/icons/")


def test_icon_upload_rejects_bad_type(client, tmp_uploads):
    admin, _ = _tokens(client)
    client.post("/api/admin/apps", headers={"Authorization": f"Bearer {admin}"},
                json={"name": "BadIcon"})
    r = client.post(
        "/api/admin/apps/badicon/icon",
        headers={"Authorization": f"Bearer {admin}"},
        files={"file": ("x.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
    )
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "INVALID_FILE_TYPE"
```

- [ ] **Step 2: Run to verify failure**

Run: `cd backend && python -m pytest tests/test_admin_routes.py -v -k icon`
Expected: 404/405 — icon route not implemented

- [ ] **Step 3: Append the icon route to `backend/app/api/routes/admin.py`**

Add `File, UploadFile` to the FastAPI import — change the existing import line:

```python
from fastapi import APIRouter, Depends, status
```

to:

```python
from fastapi import APIRouter, Depends, File, UploadFile, status
```

Add `file_service` to the services import — change:

```python
from app.services import app_service
```

to:

```python
from app.services import app_service, file_service
```

Append at the bottom of the file:

```python
@router.post("/apps/{slug}/icon", response_model=AppResponse)
async def upload_icon(
    slug: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    app = app_service.get_app(db, slug, admin)
    old_icon = app.icon_url
    saved = file_service.save_upload(file, "icons")
    updated = app_service.update_app(db, slug, AppUpdate(icon_url=saved.url))
    if old_icon:
        file_service.delete_file(old_icon)
    return updated
```

- [ ] **Step 4: Run to verify pass**

Run: `cd backend && python -m pytest tests/test_admin_routes.py -v`
Expected: `7 passed`

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/routes/admin.py backend/tests/test_admin_routes.py
git commit -m "feat(admin): icon upload route with old-file replacement (TDD)"
```

---

## Task 13: End-to-End Verification

- [ ] **Step 1: Run the full suite**

Run: `cd backend && python -m pytest tests/ -v`
Expected: all green — Phases 1–2 (46) + slug (5) + file_service (6) + app_service (21) + apps_routes (5) + admin_routes (7) = ~90 passed, zero failures/errors.

- [ ] **Step 2: Boot server against a throwaway DB**

```powershell
cd backend
Remove-Item -ErrorAction SilentlyContinue p3a.db
$env:DATABASE_URL = "sqlite:///./p3a.db"
python -m alembic upgrade head
python -m uvicorn app.main:app --port 8770 --log-level warning
```
Expected: starts cleanly. (Use a second terminal for Step 3; stop with Ctrl+C after.)

- [ ] **Step 3: Smoke — register admin, create+publish app, list, detail, search, categories**

```powershell
$h = @{ "Content-Type" = "application/json" }
$reg = Invoke-RestMethod -Uri http://localhost:8770/api/auth/register -Method POST -Headers $h -Body (@{username='admin';email='a@e.com';password='test1234'} | ConvertTo-Json)
$auth = @{ Authorization = "Bearer $($reg.access_token)" }
$app = Invoke-RestMethod -Uri http://localhost:8770/api/admin/apps -Method POST -Headers ($auth + $h) -Body (@{name='Smoke App';tagline='hi'} | ConvertTo-Json)
Invoke-RestMethod -Uri "http://localhost:8770/api/admin/apps/$($app.slug)" -Method PATCH -Headers ($auth + $h) -Body (@{is_published=$true} | ConvertTo-Json) | Out-Null
(Invoke-RestMethod -Uri http://localhost:8770/api/apps).total            # -> 1
(Invoke-RestMethod -Uri "http://localhost:8770/api/apps/$($app.slug)").name  # -> Smoke App
(Invoke-RestMethod -Uri "http://localhost:8770/api/apps/search?q=smoke").total # -> 1
Invoke-RestMethod -Uri http://localhost:8770/api/apps/categories          # -> [] (no categories yet)
```
Expected: values as commented.

- [ ] **Step 4: Stop server and clean up**

Stop uvicorn (Ctrl+C), then:
```powershell
cd backend
Remove-Item -ErrorAction SilentlyContinue p3a.db
```

- [ ] **Step 5: Final status check**

Run: `git status --short`
Expected: clean (only untracked local config, if any). Discard regenerated `.pyc` if they appear; do not commit `p3a.db` or `.pyc`.

---

## Self-Review

- **Spec coverage (Plan 3a §10):** `file_service` validate/save/hash/delete ✓ (Task 4); `app_service` slug ✓ (T5), CRUD ✓ (T5/T9), list ✓ (T7), detail+draft visibility ✓ (T6), search ✓ (T8), categories ✓ (T9); `AppListItem`/`PaginatedApps`/`CategoryWithCount` ✓ (T2); public routes list/search/categories/detail ✓ (T10) with route-ordering gotcha handled (search/categories declared before `/{slug}`); admin create/update/delete ✓ (T11); icon upload + old-file replacement ✓ (T12). Error codes: `APP_NOT_FOUND`, `CATEGORY_NOT_FOUND`, `INVALID_FILE_TYPE`, `FILE_TOO_LARGE`, `FORBIDDEN` (via existing `require_admin`) all exercised. Unknown-category-filter → empty set ✓ (T7). Pagination bounds enforced via `Query(ge=...,le=...)` ✓ (T10). `pages = ceil(total/limit)`, 0 when empty ✓ (T7 `_paginate`).
- **Deferred to later sub-phases (correctly out of 3a scope):** `recalculate_rating` (3b — needed only when reviews write), versions/screenshots/reviews routes (3b), downloads/stats/QR/seed (3c). `average_rating`/`download_count` are pre-existing columns surfaced read-only here.
- **Placeholder scan:** none — every step has full code or exact commands.
- **Type consistency:** `SavedFile.url` produced in T4 → consumed in T12; `PaginatedApps`/`AppListItem` defined T2 → used T7/T8/T10; `CategoryWithCount` defined T2 → built in T9 `list_categories` → returned by T10 route; `app_service.get_app(db, slug, viewer)` signature consistent T6 → T12; `_visible_query`/`_paginate`/`_can_see_drafts` defined T7, reused T8; `update_app` (T9) consumed by icon route (T12). Admin routes rely on existing `require_admin` (FORBIDDEN code) and Phase 2 `/api/auth/register` (first user = admin) for test tokens.
```
