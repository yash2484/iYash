# iYash Phase 3 — Backend Core Design Spec

**Date:** 2026-05-18
**Status:** Approved (brainstorming) — pending user spec review
**Branch:** `feat/phase3-backend-core`
**Depends on:** Phase 1 (models, schemas, deps) ✅, Phase 2 (auth) ✅

---

## 1. Goal

Implement the full backend catalog API on top of the existing Phase 1 data layer: app CRUD + publishing, public browse/search/categories, file uploads (icons, screenshots, releases), version management, screenshots management, user reviews with live rating recalculation, authenticated/anonymous downloads with logging, admin statistics, QR code generation, and a database seed script.

Phase 3 is **pure logic + endpoint implementation against an unchanged schema** — all 7 models and all Pydantic Create/Update/Response schemas already exist from Phase 1. No model changes, no Alembic migrations expected.

---

## 2. Existing Foundation (do not rebuild)

| Layer | State |
|---|---|
| Models | `User, App, AppVersion, Category, Review, Screenshot, Download` — complete, with relationships + `uq_review_app_user` constraint |
| Schemas | `*Create / *Update / *Response` for every resource — complete and exported from `app.schemas` |
| Deps | `get_current_user`, `get_current_user_optional`, `require_admin` — complete |
| Routes | `apps, admin, versions, screenshots, reviews, downloads` — **bare stubs** (router only), already mounted in `main.py` with prefixes `/api/apps`, `/api/admin`, `/api/versions`, `/api/screenshots`, `/api/reviews`, `/api/downloads` |
| Services | `app_service, file_service, stats_service` — **empty** (docstring only) |
| Config | `APP_NAME`, `APP_URL`, `UPLOAD_DIR`, `MAX_UPLOAD_SIZE_MB`, `DATABASE_URL` available via `get_settings()` |

---

## 3. Architecture

Strict layered architecture per CLAUDE.md: **thin route → service (all logic + DB) → model**. Routes only parse/dispatch/return. Services raise `HTTPException` with `{"detail": ..., "code": ...}` bodies.

**Service organization (decided):**

- `app_service.py` — slug generation, app CRUD, list/filter/sort/paginate, detail, search, category list, rating recalculation, version sub-resource logic, screenshot sub-resource logic.
- `file_service.py` — upload validation (MIME + extension), unique-name generation, disk write, SHA-256 hashing, deletion, path resolution per upload kind.
- `stats_service.py` — aggregate queries (totals, top apps, downloads over time, category breakdown).
- Reviews logic begins inside `app_service.py`. **Rule:** if any service file approaches CLAUDE.md's 300-line limit, split the youngest cohesive group into its own `_service.py` file (e.g. `review_service.py`) rather than exceeding the limit.

**New dependency:** `qrcode[pil]` (added to `backend/requirements.txt`) for QR PNG generation.

---

## 4. Design Decisions (locked)

| Decision | Choice | Rationale |
|---|---|---|
| Search | Case-insensitive SQL `LIKE` substring on `name`/`tagline`/`description`; rank name > tagline > description | Zero migration, adequate for single-dev catalog |
| File download | FastAPI/Starlette `FileResponse` with `Content-Disposition: attachment`; log + bump counters before responding | Identical dev/Docker behavior, no nginx coupling |
| Download counting | Every successful download inserts a `Download` row and increments `app.download_count` + `version.download_count` | Honest raw metric; dedup deferrable to stats layer |
| QR code | `GET /api/apps/{slug}/qr` → PNG (`image/png`) of a QR encoding `{APP_URL}/apps/{slug}` | Drop-in `<img src>` for frontend |
| Pagination | Query `?page=1&limit=20`; response `{items, total, page, limit, pages}` | Supports frontend infinite scroll + counts |
| Reviews | One review per `(user, app)` (enforced by existing unique constraint); create/update/delete each call `recalculate_rating(app)` synchronously | Simple, consistent average |
| Visibility | Public list/detail/search exclude `is_published == False` unless the caller is an authenticated admin | Drafts stay hidden |
| Slug | `slugify(name)`; on collision append `-2`, `-3`, … until unique | Stable public URLs |

**New schemas to add** (Phase 3, additive — existing schemas unchanged):
- `AppListItem` — lightweight app row for list/search responses (no nested versions/screenshots): `id, slug, name, tagline, icon_url, category, average_rating, download_count, is_featured, is_published, created_at`.
- `PaginatedApps` — `{items: list[AppListItem], total: int, page: int, limit: int, pages: int}` where `pages = ceil(total / limit)` (≥1; `pages = 0` only when `total = 0`).
- `StatsOverview`, `TopApp`, `CategoryBreakdownItem`, `DownloadsTimePoint` — stats DTOs (3c).

---

## 5. Endpoint Catalog

Auth column: 🌐 public · 👤 user · 🔑 admin (`require_admin`). Public app endpoints use `get_current_user_optional` to reveal drafts to admins only.

> **Route ordering (implementation gotcha):** in `apps.py`, declare `/categories`, `/search`, and any other literal sub-paths **before** the `/{slug}` route, otherwise FastAPI's path param captures `categories`/`search` as a slug. Tests must cover `GET /api/apps/categories` resolving correctly.

### Plan 3a — Apps & Files

| Method | Path | Auth | Behavior |
|---|---|---|---|
| GET | `/api/apps` | 🌐 | List published apps. Query: `page, limit, category` (slug), `sort` (`newest`\|`top_rated`\|`most_downloaded`\|`name`), `featured` (bool). Unknown `category` slug → empty result set (not an error). Returns `PaginatedApps`. Admin sees drafts when `?include_unpublished=true`. |
| GET | `/api/apps/search` | 🌐 | `?q=` substring search (name/tagline/description), ranked; paginated `PaginatedApps`. |
| GET | `/api/apps/categories` | 🌐 | List all categories with app counts. |
| GET | `/api/apps/{slug}` | 🌐 | Full `AppResponse` (category, versions, screenshots). 404 `APP_NOT_FOUND`; drafts 404 for non-admins. |
| POST | `/api/admin/apps` | 🔑 | Create app from `AppCreate`. Always generates a unique slug from `name` (suffix `-2`, `-3`, …), sets `created_by`. If `category_id` is given and unknown → 404 `CATEGORY_NOT_FOUND`. |
| PATCH | `/api/admin/apps/{slug}` | 🔑 | Partial update from `AppUpdate` (incl. `is_published`, `is_featured`). |
| DELETE | `/api/admin/apps/{slug}` | 🔑 | Delete app + cascade (versions/screenshots/reviews/downloads) + remove its files from disk. |
| POST | `/api/admin/apps/{slug}/icon` | 🔑 | Multipart icon upload (≤5MB, png/jpg/jpeg/svg/webp). Stores file, sets `icon_url`, deletes old icon. |

### Plan 3b — Versions, Screenshots, Reviews

| Method | Path | Auth | Behavior |
|---|---|---|---|
| POST | `/api/versions/{app_slug}` | 🔑 | Multipart: `AppVersionCreate` fields + release file (≤500MB, allowed release types). Stores file, computes size + SHA-256, creates `AppVersion`. |
| PATCH | `/api/versions/{version_id}` | 🔑 | Update changelog (`AppVersionUpdate`). |
| DELETE | `/api/versions/{version_id}` | 🔑 | Delete version + its release file. |
| POST | `/api/screenshots/{app_slug}` | 🔑 | Multipart screenshot upload (≤10MB, png/jpg/jpeg/webp/gif), optional caption; appends at next `sort_order`. |
| PATCH | `/api/screenshots/{screenshot_id}` | 🔑 | Update caption/sort_order (`ScreenshotUpdate`). |
| PUT | `/api/screenshots/{app_slug}/reorder` | 🔑 | Body `{ordered_ids: [int]}`; reassigns `sort_order` 0..n. |
| DELETE | `/api/screenshots/{screenshot_id}` | 🔑 | Delete screenshot + file. |
| GET | `/api/reviews/{app_slug}` | 🌐 | Paginated reviews for an app (with `user`), newest first. |
| POST | `/api/reviews/{app_slug}` | 👤 | Create review (`ReviewCreate`). 409 `REVIEW_EXISTS` if user already reviewed. Recalculates rating. |
| PATCH | `/api/reviews/{review_id}` | 👤 | Owner-only edit (`ReviewUpdate`). Recalculates rating. 403 `FORBIDDEN` if not owner. |
| DELETE | `/api/reviews/{review_id}` | 👤 | Owner or admin delete. Recalculates rating. |

### Plan 3c — Downloads, Stats, QR, Seed

| Method | Path | Auth | Behavior |
|---|---|---|---|
| GET | `/api/apps/{slug}/download` | 🌐 | Resolve latest version (or `?version_id=`). Insert `Download` (user if authed via optional, IP, UA), increment `app.download_count` + `version.download_count`, return `FileResponse` with original filename. 404 if no release. |
| GET | `/api/apps/{slug}/qr` | 🌐 | PNG QR of `{APP_URL}/apps/{slug}`. |
| GET | `/api/admin/stats/overview` | 🔑 | `StatsOverview`: total apps, published, total downloads, total reviews, avg rating, total users. |
| GET | `/api/admin/stats/top-apps` | 🔑 | Top N apps by downloads and by rating. |
| GET | `/api/admin/stats/downloads` | 🔑 | Downloads grouped by day for last `?days=30`. |
| GET | `/api/admin/stats/categories` | 🔑 | App + download counts per category. |
| — | `python seed.py` | — | **Non-destructive seed.** Aborts with a message if any apps already exist (no wipe, no duplicate rows) unless run with `--force` which deletes existing catalog rows + their files first. On a clean DB: admin user (email/password from env), ~6 categories, ~8 sample apps with generated placeholder icon/screenshot/release files on disk, sample versions + reviews; recalculates ratings. |

---

## 6. Service Function Surface (signatures)

`app_service.py`
```
generate_unique_slug(db, name) -> str
create_app(db, data: AppCreate, creator_id: int) -> App
update_app(db, slug, data: AppUpdate) -> App
delete_app(db, slug) -> None                          # also deletes files
get_app(db, slug, viewer: User | None) -> App         # 404 + draft visibility
list_apps(db, *, page, limit, category, sort, featured, include_unpublished, viewer) -> PaginatedApps
search_apps(db, q, *, page, limit, viewer) -> PaginatedApps
list_categories(db) -> list[CategoryResponse]          # with app counts
recalculate_rating(db, app: App) -> None
# versions
add_version(db, app_slug, data: AppVersionCreate, upload) -> AppVersion
update_version(db, version_id, data: AppVersionUpdate) -> AppVersion
delete_version(db, version_id) -> None
# screenshots
add_screenshot(db, app_slug, upload, caption) -> Screenshot
update_screenshot(db, sid, data) -> Screenshot
reorder_screenshots(db, app_slug, ordered_ids) -> list[Screenshot]
delete_screenshot(db, sid) -> None
# reviews
list_reviews(db, app_slug, page, limit) -> paginated
create_review(db, app_slug, user, data: ReviewCreate) -> Review
update_review(db, review_id, user, data: ReviewUpdate) -> Review
delete_review(db, review_id, user) -> None
# downloads
register_download(db, slug, version_id, user, ip, ua) -> tuple[path, filename]
```

`file_service.py`
```
ALLOWED = {icons:{...}, screenshots:{...}, releases:{...}, avatars:{...}}
MAX_BYTES = {icons:5MB, screenshots:10MB, releases:500MB, avatars:2MB}
validate_upload(upload, kind) -> None                  # MIME + extension + size
save_upload(upload, kind) -> SavedFile(path,size,sha256,original_name)
delete_file(path) -> None                              # safe, no-op if missing
```

`stats_service.py`
```
overview(db) -> StatsOverview
top_apps(db, n=5) -> {by_downloads, by_rating}
downloads_by_day(db, days=30) -> list[DownloadsTimePoint]
category_breakdown(db) -> list[CategoryBreakdownItem]
```

`utils/qrcode_util.py` (QR generation lives in utils, not a service — it has no DB/business logic)
```
build_qr_png(url: str) -> bytes                        # PNG bytes via qrcode[pil]
```

---

## 7. Error Codes

`APP_NOT_FOUND` (404), `CATEGORY_NOT_FOUND` (404, on app create/update with unknown `category_id`), `VERSION_NOT_FOUND` (404), `SCREENSHOT_NOT_FOUND` (404), `REVIEW_NOT_FOUND` (404), `REVIEW_EXISTS` (409), `FORBIDDEN` (403), `NO_RELEASE_AVAILABLE` (404), `INVALID_FILE_TYPE` (400), `FILE_TOO_LARGE` (413), pagination bounds (422 via schema validation: `page ≥ 1`, `1 ≤ limit ≤ 100`). All bodies: `{"detail": <human>, "code": <CODE>}`. (No `SLUG_TAKEN`: slugs are always auto-uniquified and `AppCreate` has no slug field.)

---

## 8. File Handling Rules (CLAUDE.md-aligned)

- Validate **both** MIME type and extension; reject on mismatch (`INVALID_FILE_TYPE`).
- Enforce per-kind size caps (`FILE_TOO_LARGE`).
- Store as `{uuid4hex}_{sanitized_original}` under `UPLOAD_DIR/{icons|screenshots|releases|avatars}/`.
- Compute SHA-256 after write; persist on the version row (releases).
- `*_url` / `file_path` stored as a relative URL path the frontend/nginx can serve (`/uploads/<kind>/<file>`).
- Deleting an app/version/screenshot deletes its file(s) from disk; missing file is a no-op, never a 500.

---

## 9. Testing Strategy

TDD per task. Reuse Phase 2 `tests/conftest.py` fixtures (`db_session`, `client`). Add a `tmp_uploads` fixture that points `UPLOAD_DIR` at `tmp_path` (monkeypatch + `get_settings.cache_clear()`), so file tests never touch the real `uploads/`.

- **Service tests** against `db_session`: slug collisions, draft visibility, pagination math, sort orders, rating recalculation (incl. delete-to-zero), review uniqueness, file validation rejects, SHA-256 correctness, download counter increments.
- **Route tests** via `client`: auth gating (401/403), 404 codes, multipart uploads (using `io.BytesIO`), QR returns `image/png`, download returns file bytes + `Content-Disposition`.
- **Seed test:** run `seed` entrypoint against `db_session`, assert row counts and that ratings are recalculated.
- Per CLAUDE.md, no logic in routes — service tests carry the behavioral coverage.

---

## 10. Sub-Phase Plan Split

One spec → three sequential implementation plans, each its own branch checkpoint cadence (stop every 5–6 steps, summarize, await approval):

- **3a — Apps & Files:** `file_service`, `app_service` (slug/CRUD/list/detail/search/categories), `apps.py` public routes, `admin.py` app routes + icon upload, `AppListItem`/`PaginatedApps` schemas. ~7–9 TDD tasks.
- **3b — Versions, Screenshots, Reviews:** version + screenshot + review service functions and routes, rating recalculation wired to review writes. ~7–9 TDD tasks.
- **3c — Downloads, Stats, QR, Seed:** download endpoint, `stats_service` + stats routes, QR endpoint, `seed.py`, end-to-end verification + `phase-3-complete` tag. ~6–8 TDD tasks.

Each plan ends with full `pytest tests/` green and a smoke test before its checkpoint.

---

## 11. Out of Scope (YAGNI)

No FTS5, no IP-dedup of downloads, no per-resource service explosion, no background jobs, no caching layer, no rate limiting beyond Phase 2's auth limits, no soft-delete, no audit log, no pagination cursors, no image resizing/thumbnails. Frontend is Phases 4–6.
