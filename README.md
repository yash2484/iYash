# iYash

> A personal app store — a polished, full-stack web application where a single admin publishes apps (web apps, mobile APKs/PWAs, CLI tools) for friends to browse, download, review, and rate.

**iYash is not a marketplace.** It's a portfolio-grade catalog for one developer's apps that looks and feels like a real app store.

---

## Status

| Phase | Description | Status |
|---|---|---|
| **1** | **Backend Foundation** | ✅ **Complete** |
| 2 | Backend Auth (JWT + OAuth) | ⏳ Planned |
| 3 | Backend Core (apps, reviews, downloads) | ⏳ Planned |
| 4 | Frontend Foundation | ⏳ Scaffolded |
| 5 | Frontend Pages | ⏳ Scaffolded |
| 6 | Admin Frontend | ⏳ Scaffolded |
| 7 | CLI | ⏳ Scaffolded |
| 8 | DevOps (Docker + nginx) | ⏳ Scaffolded |
| 9 | Polish | ⏳ Planned |

### What Phase 1 delivers

- FastAPI app entry point with CORS, static `/uploads` mount, and `/api/health`
- All 7 SQLAlchemy 2.0 models (`User`, `Category`, `App`, `AppVersion`, `Screenshot`, `Review`, `Download`) with relationships and cascades
- Full Pydantic v2 schema layer (Create / Update / Response variants)
- Alembic migration creating all 7 tables in SQLite
- JWT access + refresh tokens (HS256) and bcrypt password hashing with **7 passing TDD tests**
- Dependency injection: `get_db`, `get_current_user`, `get_current_user_optional`, `require_admin`
- Stub routers wired into the app for Phases 2–3
- Full directory scaffolding for the frontend (Vite + React + Tailwind), CLI (Click), and DevOps (Docker, nginx, Makefile)

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                    NGINX (:80)                       │
│         reverse proxy + static file serving          │
├──────────────────────┬──────────────────────────────┤
│   /* → Frontend      │   /api/* → Backend           │
│   React + Vite       │   FastAPI + SQLAlchemy        │
│   TailwindCSS        │   SQLite + Local FS           │
└──────────────────────┴──────────────────────────────┘
         ▲                        ▲
         │                        │
    iyash-cli ────── HTTP ────────┘
```

**Stack:** React (Vite) → FastAPI → SQLite → Local filesystem
**Auth:** JWT (access + refresh) + OAuth 2.0 (Google, GitHub)
**Deploy:** Docker Compose (frontend + backend + nginx)

---

## Quickstart (Phase 1 backend)

```bash
cd backend
pip install -r requirements.txt
cp .env.example .env   # then fill in SECRET_KEY and JWT_SECRET
alembic upgrade head   # creates iyash.db with 7 tables
pytest tests/ -v       # should report 7 passed
uvicorn app.main:app --reload
```

Then visit:
- `http://localhost:8000/api/health` → `{"status":"ok","app":"iYash"}`
- `http://localhost:8000/api/docs` → Swagger UI

---

## Project structure

```
iyash/
├── CLAUDE.md              # Single source of truth for design and conventions
├── docker-compose.yml     # Phase 8 (stub)
├── Makefile
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI entry point
│   │   ├── config.py          # pydantic-settings
│   │   ├── database.py        # SQLAlchemy engine + session
│   │   ├── models/            # 7 SQLAlchemy 2.0 models
│   │   ├── schemas/           # Pydantic v2 DTOs
│   │   ├── api/
│   │   │   ├── deps.py        # get_db, get_current_user, require_admin
│   │   │   └── routes/        # auth, apps, admin, versions, screenshots, reviews, downloads
│   │   ├── services/          # Business logic (stubs — Phase 2/3)
│   │   ├── utils/security.py  # JWT + bcrypt
│   │   └── middleware/
│   ├── alembic/               # Migrations
│   ├── tests/                 # pytest — TDD'd security utils
│   └── requirements.txt
├── frontend/                  # Vite + React + Tailwind (scaffolded)
├── cli/                       # Click-based CLI (scaffolded)
└── docs/                      # Specs and plans
```

---

## Design system

iYash uses a single warm, earth-toned palette throughout:

| Token | Hex | Usage |
|---|---|---|
| `primary-dark` | `#5a2b29` | Headers, primary buttons, headings |
| `primary-accent` | `#9c5924` | Hover states, active links |
| `secondary` | `#cb9960` | Tags, badges, featured glow |
| `light-warm` | `#e7d7ad` | Card backgrounds, cream surfaces |
| `muted-sage` | `#b0b397` | Success states, rating stars |

Glassmorphism cards, smooth 200–300ms micro-interactions, and dark mode are baked into the Tailwind config.

See [`CLAUDE.md`](./CLAUDE.md) for the complete design system, conventions, and build order.
