# iYash — Project Initialization & Phase 1 Design

**Date:** 2026-05-05  
**Scope:** Full directory scaffold (all 9 phases) + complete Phase 1 backend foundation implementation

---

## Goal

Bootstrap the iYash personal app store project from zero. By the end of this work:
- The full directory tree exists for all phases (backend, frontend, CLI, DevOps)
- Phase 1 (Backend Foundation) is fully implemented and runnable
- `uvicorn app.main:app --reload` starts successfully from `backend/`
- Alembic migration creates the SQLite database with all 7 tables

---

## What Gets Fully Implemented (Phase 1)

### `backend/app/config.py`
Pydantic-settings `Settings` class reading from `.env`. Fields:
- `APP_NAME`, `APP_URL`, `SECRET_KEY`
- `DATABASE_URL` (default: `sqlite:///./iyash.db`)
- `JWT_SECRET`, `JWT_ACCESS_EXPIRE_MINUTES` (15), `JWT_REFRESH_EXPIRE_DAYS` (7)
- `GOOGLE_CLIENT_ID/SECRET/REDIRECT_URI`, `GITHUB_CLIENT_ID/SECRET/REDIRECT_URI`
- `UPLOAD_DIR` (default: `./uploads`), `MAX_UPLOAD_SIZE_MB` (500)
- `VITE_API_URL`, `VITE_APP_NAME`

Singleton `get_settings()` cached with `@lru_cache`.

### `backend/app/database.py`
- SQLAlchemy engine with `connect_args={"check_same_thread": False}`
- `SessionLocal` factory
- `Base` declarative base
- `get_db()` generator (used as FastAPI dependency)

### `backend/app/models/` — 7 Models

| Model | Table | Key Fields |
|---|---|---|
| `User` | `users` | id, username, email, hashed_password, is_admin, avatar_url, oauth_provider, oauth_id, created_at |
| `Category` | `categories` | id, name, slug, icon, description |
| `App` | `apps` | id, name, slug, tagline, description, category_id, icon_url, is_published, is_featured, average_rating, download_count, install_instructions (JSON), created_by, created_at |
| `AppVersion` | `app_versions` | id, app_id, version_string, changelog, file_path, file_size, sha256_hash, platform, download_count, created_at |
| `Screenshot` | `screenshots` | id, app_id, file_path, caption, sort_order |
| `Review` | `reviews` | id, app_id, user_id, rating (1-5), body, created_at |
| `Download` | `downloads` | id, app_id, version_id, user_id (nullable), ip_address, user_agent, downloaded_at |

Relationships:
- `App` → `Category` (many-to-one)
- `App` → `AppVersion`, `Screenshot`, `Review`, `Download` (one-to-many)
- `Review` → `User` (many-to-one)

### `backend/app/schemas/` — Pydantic DTOs

One file per model resource. Each has `*Base`, `*Create`, `*Update`, `*Response` variants.  
`UserResponse` never exposes `hashed_password`.  
`AppResponse` includes nested `CategoryResponse` and computed `average_rating`.

### `backend/app/api/deps.py`
- `get_db` — yields DB session
- `get_current_user` — decodes JWT Bearer token, returns `User` or raises 401
- `get_current_user_optional` — same but returns `None` if no token (for public endpoints)
- `require_admin` — calls `get_current_user`, raises 403 if not admin

### `backend/app/utils/security.py`
- `hash_password(plain: str) -> str` — bcrypt
- `verify_password(plain: str, hashed: str) -> bool` — bcrypt
- `create_access_token(data: dict) -> str` — HS256 JWT, 15-min expiry
- `create_refresh_token(data: dict) -> str` — HS256 JWT, 7-day expiry
- `decode_token(token: str) -> dict` — raises `HTTPException(401)` on invalid/expired

### `backend/app/main.py`
FastAPI app with:
- CORS middleware (origins from config)
- Router registrations (stubs for now, filled in later phases)
- Static files mount for `/uploads`
- `/api/health` ping endpoint

### `backend/requirements.txt`
```
fastapi==0.115.0
uvicorn[standard]==0.30.6
sqlalchemy==2.0.35
alembic==1.13.3
pydantic-settings==2.5.2
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.12
httpx==0.27.2
qrcode[pil]==8.0
pillow==10.4.0
slowapi==0.1.9
```

### Alembic
- `alembic init alembic` inside `backend/`
- `env.py` wired to import `Base` and `DATABASE_URL` from app
- Initial migration: `alembic revision --autogenerate -m "initial schema"`
- Migration applied: `alembic upgrade head`

---

## What Gets Scaffolded (Stubs Only)

### Backend stubs
```
backend/app/api/routes/auth.py        # empty router
backend/app/api/routes/apps.py
backend/app/api/routes/admin.py
backend/app/api/routes/versions.py
backend/app/api/routes/screenshots.py
backend/app/api/routes/reviews.py
backend/app/api/routes/downloads.py
backend/app/services/auth_service.py  # empty
backend/app/services/app_service.py
backend/app/services/file_service.py
backend/app/services/stats_service.py
backend/app/utils/oauth.py
backend/app/middleware/rate_limiter.py
backend/seed.py
```

### Frontend stubs (Vite/React project, no logic)
```
frontend/src/api/client.js
frontend/src/api/apps.js
frontend/src/contexts/AuthContext.jsx
frontend/src/contexts/ThemeContext.jsx
frontend/src/components/ui/         (Button, Input, Modal, Skeleton, Badge, Toast)
frontend/src/components/layout/     (Navbar, Footer, MobileNav)
frontend/src/pages/                 (Home, Browse, AppDetail, Login, Register, Profile)
frontend/src/pages/admin/           (Dashboard, ManageApps, CreateApp, EditApp, Analytics)
frontend/src/hooks/
frontend/src/utils/
```

### CLI stubs
```
cli/iyash_cli/__init__.py
cli/iyash_cli/main.py
cli/setup.py
cli/pyproject.toml
```

### DevOps stubs
```
docker-compose.yml
nginx.conf
Makefile
.env.example
backend/Dockerfile
frontend/Dockerfile
frontend/vite.config.js
frontend/tailwind.config.js
frontend/package.json
```

---

## End State Verification

```bash
cd backend
pip install -r requirements.txt
alembic upgrade head        # creates iyash.db with 7 tables
uvicorn app.main:app --reload
# → http://localhost:8000/api/docs  (Swagger UI)
# → http://localhost:8000/api/health  ({"status": "ok"})
```

---

## Out of Scope (Future Phases)

- Auth routes (Phase 2)
- App/review/download logic (Phase 3)
- Any working frontend (Phases 4–6)
- CLI commands (Phase 7)
- Docker builds (Phase 8)
