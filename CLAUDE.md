# CLAUDE.md — iYash App Store

> **This file is the single source of truth for Claude Code working on this project.**
> Read this ENTIRELY before writing any code. Re-read relevant sections before modifying any module.

---

## 🧠 WHAT THIS PROJECT IS

iYash is a **personal app store** — a full-stack web application where a single admin (Yash) publishes apps he builds (web apps, mobile APKs/PWAs, CLI tools), and his friends can browse, download, review, and rate them.

**It is NOT** a marketplace, not multi-vendor, not a SaaS. It's a polished portfolio-grade project that should feel like a real app store but serves one developer's catalog.

**The name "iYash" is a placeholder.** The real name is stored in the `APP_NAME` environment variable. Never hardcode "iYash" in UI strings — always reference the env var or config.

---

## 👤 WORKING PREFERENCES (Yash) — READ BEFORE STARTING ANY WORK

These are the project owner's standing instructions for how Claude Code should work here. They override default agent behavior.

1. **Brainstorm before implementation, always.** Never jump straight to code. For any new feature/phase, use the brainstorming skill to explore intent, requirements, and design first, then produce a written design spec + task plan under `docs/superpowers/` for review *before* writing implementation code.

2. **Review checkpoints every 5–6 steps.** While executing any phase/plan, stop after every 5–6 steps (or at a natural task/phase boundary, whichever comes first), give a concise summary of what changed and the evidence (test output, etc.), and wait for explicit approval before continuing. Do not run an entire phase unattended.

3. **One feature branch per phase.** Each phase starts on its own branch off `main` (naming: `feat/phaseN-<short-name>`, e.g. `feat/phase3-backend-core`). Phases 1–2 were committed directly to `main` (legacy); from Phase 3 onward use branches and finish via the finishing-a-development-branch flow.

4. **Plan-driven, TDD workflow.** Follow the spec → plan → execute-task-by-task loop. Tests are written before implementation per task. Verify with real command output before claiming anything passes.

5. **Defer cosmetic review nits.** During plan execution, do not loop on cosmetic Important/Minor code-review issues mid-stream — collect them and address in an end-of-phase cleanup pass.

6. **Milestone tags.** On phase completion, tag `phase-N-complete` at the final commit and push it (done for Phase 2).

---

## 🏗️ ARCHITECTURE AT A GLANCE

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
    (Python CLI, runs on user's machine)
```

**Stack**: React (Vite) → FastAPI → SQLite → Local filesystem
**Auth**: JWT (access+refresh) + OAuth 2.0 (Google, GitHub)
**Deploy**: Docker Compose (frontend + backend + nginx)

---

## 📁 PROJECT STRUCTURE

```
iyash/
├── CLAUDE.md              ← YOU ARE HERE
├── README.md
├── docker-compose.yml
├── Makefile
├── .env.example
│
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app entry point
│   │   ├── config.py          # pydantic-settings, all env vars
│   │   ├── database.py        # SQLAlchemy engine + session factory
│   │   ├── models/            # SQLAlchemy ORM models
│   │   ├── schemas/           # Pydantic request/response DTOs
│   │   ├── api/
│   │   │   ├── deps.py        # Dependency injection (get_db, get_current_user, require_admin)
│   │   │   └── routes/        # Route handlers grouped by resource
│   │   ├── services/          # Business logic (NO db queries in routes)
│   │   ├── utils/             # Pure utility functions
│   │   └── middleware/        # Rate limiting, error handling
│   ├── alembic/               # DB migrations
│   ├── uploads/               # File storage (icons/, screenshots/, releases/, avatars/)
│   ├── seed.py                # Database seeding script
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── src/
│   │   ├── api/               # Axios client + per-resource API modules
│   │   ├── hooks/             # Custom React hooks
│   │   ├── contexts/          # Auth + Theme providers
│   │   ├── components/        # Reusable UI (layout/, apps/, reviews/, auth/, admin/, ui/)
│   │   ├── pages/             # Route-level page components
│   │   └── utils/             # Formatters, validators, constants
│   ├── tailwind.config.js
│   ├── vite.config.js
│   ├── Dockerfile
│   └── package.json
│
└── cli/
    ├── iyash_cli/             # Click-based CLI tool
    ├── setup.py
    └── pyproject.toml
```

### Where things live — decision framework

| "I need to..." | Go to |
|---|---|
| Add a new API endpoint | `backend/app/api/routes/` — create or edit the relevant resource file |
| Add business logic | `backend/app/services/` — NEVER put logic in route handlers |
| Change the database | `backend/app/models/` → then `alembic revision --autogenerate` |
| Add a new React page | `frontend/src/pages/` → then add route in `App.jsx` |
| Add a reusable component | `frontend/src/components/ui/` for generic, `components/{domain}/` for domain-specific |
| Add an API call from frontend | `frontend/src/api/` — one file per backend resource |
| Change styling/theme | `frontend/tailwind.config.js` for tokens, `frontend/src/index.css` for globals |
| Add a CLI command | `cli/iyash_cli/` — group by resource (auth.py, apps.py, versions.py) |

---

## 🎨 DESIGN SYSTEM — MANDATORY REFERENCE

### Color Palette

**These are the ONLY brand colors. Do not invent new colors.**

| Token | Hex | RGB | Usage |
|---|---|---|---|
| `primary-dark` | `#5a2b29` | `rgb(90, 43, 41)` | Headers, nav, footers, primary buttons, headings |
| `primary-accent` | `#9c5924` | `rgb(156, 89, 36)` | Hover states, active elements, links, metadata text |
| `secondary` | `#cb9960` | `rgb(203, 153, 96)` | Secondary buttons, tags, badges, featured glow |
| `light-warm` | `#e7d7ad` | `rgb(231, 215, 173)` | Card backgrounds, light surfaces, cream tones |
| `muted-sage` | `#b0b397` | `rgb(176, 179, 151)` | Success states, subtle accents, rating stars |

**Dark mode overrides:**
| Token | Value |
|---|---|
| `bg-base` | `#1a1210` |
| `bg-surface` | `rgba(90, 43, 41, 0.3)` |
| `text-primary` | `#e7d7ad` |
| `text-secondary` | `#cb9960` |

### Tailwind Config Pattern

```js
// tailwind.config.js — extend, don't replace
module.exports = {
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        brand: {
          dark: '#5a2b29',
          accent: '#9c5924',
          secondary: '#cb9960',
          light: '#e7d7ad',
          sage: '#b0b397',
        },
        surface: {
          dark: '#1a1210',
        }
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
    }
  }
}
```

### Glassmorphism — The Exact Recipe

Use this for ALL cards, modals, and floating UI:

```css
/* Light mode */
.glass {
  background: rgba(231, 215, 173, 0.15);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border: 1px solid rgba(231, 215, 173, 0.25);
  border-radius: 16px;
  box-shadow: 0 8px 32px rgba(90, 43, 41, 0.1);
}

/* Dark mode */
.dark .glass {
  background: rgba(90, 43, 41, 0.25);
  border: 1px solid rgba(203, 153, 96, 0.15);
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
}
```

**Do NOT:**
- Use plain white cards (`bg-white`) — always use glassmorphism or a warm-tinted surface
- Use pure black text — use `#3a3a3a` for body, `#5a2b29` for headings
- Use blue links — links are `#9c5924`, hover `#cb9960`
- Use generic grays for borders — use `rgba(231, 215, 173, 0.25)` or `rgba(90, 43, 41, 0.1)`

### Micro-interactions — Required on Every Interactive Element

```css
/* Buttons */
.btn { transition: all 200ms ease; }
.btn:hover { transform: scale(1.02); }
.btn:active { transform: scale(0.98); }

/* Cards */
.card { transition: all 300ms ease; }
.card:hover { transform: translateY(-4px); box-shadow: /* enhanced */; }

/* Page entrance */
.page-enter { animation: fadeIn 300ms ease; }
```

**Every async operation needs:**
1. A loading skeleton (not a spinner — use skeleton shapes matching the content layout)
2. An error state (friendly message + retry button)
3. An empty state (illustration or icon + helpful text)

---

## 🔒 BACKEND CONVENTIONS

### Layered Architecture — STRICT

```
Route Handler (thin) → Service Layer (logic) → Model/DB (data)
```

**Route handlers ONLY:**
- Parse and validate request (Pydantic does this)
- Call the appropriate service function
- Return the response

**Service layer ONLY:**
- Contains ALL business logic
- Performs database queries via SQLAlchemy
- Raises `HTTPException` for error cases
- Is independently testable

**Example of CORRECT layering:**

```python
# ❌ WRONG — logic in route handler
@router.post("/apps")
async def create_app(data: AppCreate, db: Session = Depends(get_db)):
    existing = db.query(App).filter(App.slug == slugify(data.name)).first()
    if existing:
        raise HTTPException(409, "App already exists")
    app = App(**data.dict(), slug=slugify(data.name))
    db.add(app)
    db.commit()
    return app

# ✅ CORRECT — route calls service
@router.post("/apps")
async def create_app(
    data: AppCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    return app_service.create_app(db, data, current_user.id)
```

### Naming Conventions

| Thing | Convention | Example |
|---|---|---|
| Models | PascalCase singular | `App`, `AppVersion`, `Review` |
| Tables | snake_case plural | `apps`, `app_versions`, `reviews` |
| Route files | snake_case resource | `apps.py`, `reviews.py` |
| Service files | snake_case + `_service` | `app_service.py` |
| API paths | kebab-case plural | `/api/apps`, `/api/app-versions` |
| Pydantic schemas | PascalCase + verb | `AppCreate`, `AppUpdate`, `AppResponse` |
| Env vars | UPPER_SNAKE | `DATABASE_URL`, `JWT_SECRET` |

### Error Handling Pattern

Always return consistent error JSON:

```python
{
    "detail": "Human-readable message",
    "code": "MACHINE_READABLE_CODE"  # e.g., "APP_NOT_FOUND", "INVALID_FILE_TYPE"
}
```

Use a custom exception class:

```python
class AppError(HTTPException):
    def __init__(self, status_code: int, detail: str, code: str):
        super().__init__(status_code=status_code, detail={"detail": detail, "code": code})
```

### File Upload Rules

1. **Validate MIME type AND extension** — never trust just the extension
2. **Generate unique filenames** — `{uuid}_{original_name}` to prevent collisions
3. **Compute SHA-256 hash** after saving, store in database
4. **Organize by type**: `uploads/icons/`, `uploads/screenshots/`, `uploads/releases/`, `uploads/avatars/`
5. **Max sizes**: Icons 5MB, Screenshots 10MB, Releases 500MB, Avatars 2MB
6. **Allowed types**:
   - Icons: `.png`, `.jpg`, `.jpeg`, `.svg`, `.webp`
   - Screenshots: `.png`, `.jpg`, `.jpeg`, `.webp`, `.gif`
   - Releases: `.zip`, `.tar.gz`, `.apk`, `.exe`, `.dmg`, `.deb`, `.AppImage`, `.py`, `.sh`, `.js`
     - Implementation note (Phase 3a `file_service`): extensions are matched via lowercased `os.path.splitext`, so the allow-list stores `.gz`/`.tgz` (a `.tar.gz` upload's extension is `.gz`) and `.appimage`. Release MIME is permissive (`octet-stream` accepted); image kinds enforce MIME strictly.

### Database Migration Workflow

```bash
# After changing any model:
cd backend
alembic revision --autogenerate -m "describe what changed"
alembic upgrade head

# NEVER edit migration files after they've been applied
# NEVER delete migration files
# If you mess up, create a new migration to fix it
```

---

## ⚛️ FRONTEND CONVENTIONS

### Component Patterns

**Functional components only. No class components.**

```jsx
// EVERY component follows this structure:
import { useState } from 'react';

/**
 * AppCard displays a single app in the grid view.
 * @param {Object} props
 * @param {Object} props.app - App data object
 * @param {Function} props.onClick - Click handler
 */
export default function AppCard({ app, onClick }) {
  // 1. Hooks at the top
  const [isHovered, setIsHovered] = useState(false);

  // 2. Derived state / computations
  const ratingDisplay = app.average_rating.toFixed(1);

  // 3. Handlers
  const handleClick = () => onClick(app.slug);

  // 4. Early returns for edge cases
  if (!app) return null;

  // 5. Render
  return (
    <div className="glass rounded-2xl p-4 cursor-pointer card" onClick={handleClick}>
      {/* ... */}
    </div>
  );
}
```

### State Management Rules

| Data Type | Where to Store | Why |
|---|---|---|
| Auth state (user, tokens) | `AuthContext` | Global, needed everywhere |
| Theme (dark/light) | `ThemeContext` | Global, affects all components |
| Server data (apps, reviews) | Component state via hooks (`useApps`) | Fetch on mount, re-fetch on mutation |
| Form state | Local `useState` | Ephemeral, component-scoped |
| UI state (modals, dropdowns) | Local `useState` | Ephemeral, component-scoped |

**No Redux. No Zustand. Context + hooks is sufficient for this scale.**

### API Client Pattern

```js
// frontend/src/api/client.js
// Axios instance with:
// 1. Base URL from env
// 2. Request interceptor: attach access token
// 3. Response interceptor: on 401, try refresh token, retry original request once
// 4. On refresh failure: clear auth state, redirect to login

// Per-resource modules export functions, not classes:
// frontend/src/api/apps.js
export const getApps = (params) => client.get('/apps', { params });
export const getApp = (slug) => client.get(`/apps/${slug}`);
export const downloadApp = (slug) => client.get(`/apps/${slug}/download`, { responseType: 'blob' });
```

### Routing Structure

```jsx
// App.jsx routes
/                       → Home
/browse                 → Browse (with query params for filters)
/apps/:slug             → AppDetail
/login                  → Login
/register               → Register
/profile                → Profile (protected)
/admin                  → Dashboard (admin protected)
/admin/apps             → ManageApps (admin protected)
/admin/apps/new         → CreateApp (admin protected)
/admin/apps/:slug/edit  → EditApp (admin protected)
/admin/analytics        → Analytics (admin protected)
*                       → NotFound
```

### TailwindCSS Rules

- **Use the brand tokens**: `text-brand-dark`, `bg-brand-light`, `border-brand-secondary`, etc.
- **Responsive**: Always design mobile-first, then add `sm:`, `md:`, `lg:` breakpoints
- **Dark mode**: Use `dark:` prefix — `dark:bg-surface-dark`, `dark:text-brand-light`
- **No arbitrary values** unless absolutely necessary (prefer extending the config)
- **Component classes**: Extract repeated patterns into `@apply` utilities in `index.css`, but sparingly — prefer Tailwind classes inline

---

## 🔧 CLI CONVENTIONS

- Use `click` for CLI framework, `rich` for pretty output (tables, progress bars, panels)
- Use `httpx` for HTTP requests (async support, modern API)
- Store config at `~/.iyash/config.json` — server URL + tokens
- Auto-refresh expired tokens silently before any API call
- Exit codes: 0 = success, 1 = user error, 2 = server error, 3 = auth error
- All destructive operations require `--yes` flag or interactive confirmation

---

## 🚀 BUILD ORDER — FOLLOW THIS SEQUENCE

Building out of order causes dependency hell. Follow this exactly:

### Phase 1: Backend Foundation
1. `config.py` — all settings from `.env`
2. `database.py` — engine, session, Base
3. `models/` — all 7 models
4. Alembic init + initial migration
5. `schemas/` — all Pydantic DTOs
6. `api/deps.py` — dependency injection functions
7. `utils/security.py` — JWT + password hashing

### Phase 2: Backend Auth
8. `services/auth_service.py`
9. `api/routes/auth.py` — register, login, refresh, logout, me
10. `utils/oauth.py` + OAuth routes
11. `middleware/rate_limiter.py`
12. Test auth flow manually with httpie or curl

### Phase 3: Backend Core
13. `services/app_service.py` + `services/file_service.py`
14. `api/routes/apps.py` — public endpoints (list, detail, search, categories)
15. `api/routes/admin.py` — CRUD + file uploads
16. `api/routes/versions.py` — version management
17. `api/routes/screenshots.py` — screenshot management
18. `api/routes/reviews.py` — user reviews
19. `api/routes/downloads.py` — download + logging
20. `services/stats_service.py` + stats routes
21. QR code generation endpoint
22. `seed.py` — populate with sample data

### Phase 4: Frontend Foundation
23. Vite + React + Tailwind setup
24. `tailwind.config.js` with brand colors
25. `index.css` — CSS variables, glassmorphism utilities, animations
26. All `ui/` components (Button, Input, Modal, Skeleton, Badge, Toast, SearchBar, etc.)
27. `ThemeContext` + dark mode toggle
28. `api/client.js` with interceptors
29. `AuthContext` + auth hooks

### Phase 5: Frontend Pages
30. `Layout.jsx` + `Navbar.jsx` + `Footer.jsx` + `MobileNav.jsx`
31. `Login.jsx` + `Register.jsx` + `LoginForm.jsx` + `RegisterForm.jsx`
32. `Home.jsx` — hero banner, what's new, categories, top rated
33. `Browse.jsx` — grid, filters, search, sort, infinite scroll
34. `AppDetail.jsx` — screenshots, versions, reviews, install tabs, QR modal
35. `Profile.jsx`

### Phase 6: Admin Frontend
36. `admin/Dashboard.jsx` — stats cards
37. `admin/ManageApps.jsx` — app list with actions
38. `admin/CreateApp.jsx` + `AppUploadForm.jsx`
39. `admin/EditApp.jsx` + version/screenshot/instruction management
40. `admin/Analytics.jsx`

### Phase 7: CLI
41. CLI project setup (setup.py, pyproject.toml)
42. Config management
43. Auth commands
44. App commands
45. Publish/version commands

### Phase 8: DevOps
46. Backend Dockerfile (multi-stage)
47. Frontend Dockerfile (multi-stage, nginx)
48. `docker-compose.yml`
49. `nginx.conf`
50. `Makefile`
51. `.env.example`

### Phase 9: Polish
52. README.md
53. Test all flows end-to-end
54. Fix responsive issues
55. Verify dark mode on all pages
56. Check all loading/error/empty states

---

## 🧪 SELF-VERIFICATION CHECKLIST

After completing each phase, verify before moving on:

### After Phase 2 (Auth):
```bash
# These should all work:
curl -X POST localhost:8000/api/auth/register -H "Content-Type: application/json" -d '{"username":"test","email":"test@test.com","password":"test1234"}'
curl -X POST localhost:8000/api/auth/login -H "Content-Type: application/json" -d '{"email":"test@test.com","password":"test1234"}'
# Should return access_token + refresh_token
```

### After Phase 3 (Core API):
```bash
# Seed the database
python seed.py
# Verify apps list
curl localhost:8000/api/apps
# Verify search
curl "localhost:8000/api/apps/search?q=calculator"
# Verify detail
curl localhost:8000/api/apps/sample-app-slug
```

### After Phase 5 (Frontend):
- [ ] Home page loads with hero, categories, what's new
- [ ] Can register and login
- [ ] Can browse and search apps
- [ ] App detail page shows all tabs (description, install, versions, reviews)
- [ ] Dark mode toggle works on every page
- [ ] Mobile layout doesn't break

### After Phase 6 (Admin):
- [ ] Admin dashboard shows stats
- [ ] Can create a new app with icon upload
- [ ] Can upload a version with file
- [ ] Can upload and reorder screenshots
- [ ] Can set install instructions per platform
- [ ] Can toggle featured and published status

### After Phase 8 (Docker):
- [ ] `docker compose up` starts everything
- [ ] `localhost` shows the store
- [ ] `localhost/api/docs` shows Swagger
- [ ] File uploads persist across container restarts

---

## 🐛 DEBUGGING GUIDE

### Common Issues and Fixes

| Symptom | Likely Cause | Fix |
|---|---|---|
| CORS errors in browser | Backend CORS not configured for frontend origin | Add `http://localhost:3000` to `allow_origins` in `main.py` |
| 401 on every request | Token expired or not sent | Check axios interceptor attaches `Authorization` header |
| File upload returns 413 | Nginx body size limit | Add `client_max_body_size 500M;` to nginx.conf |
| SQLite "database locked" | Multiple concurrent writes | Use `connect_args={"check_same_thread": False}` and connection pooling |
| Glassmorphism not visible | `backdrop-filter` not supported or no contrast | Ensure background behind glass element is colorful enough for blur to show |
| Dark mode flickers on load | Theme state not initialized from localStorage | Read theme from `localStorage` before React hydrates (script in `index.html`) |
| OAuth redirect fails | Callback URL mismatch | Verify `GOOGLE_REDIRECT_URI` / `GITHUB_REDIRECT_URI` in `.env` matches provider config |
| CLI can't connect | Wrong server URL | Run `iyash config show` and verify `server_url` |

### When Something Breaks

1. **Read the error message fully** — don't skim
2. **Check the network tab** (frontend) or **server logs** (backend) first
3. **Isolate the layer**: Is it a frontend render issue, an API issue, or a database issue?
4. **Test the API directly** with curl before blaming the frontend
5. **Check the migration state**: `alembic current` — is the DB up to date?

---

## 📏 QUALITY STANDARDS

### Code I Will Reject

- Route handlers with business logic (use services)
- Components without loading/error/empty states
- Hardcoded colors not from the brand palette
- `any` types or missing JSDoc on component props
- API calls without error handling
- Console.log left in production code
- Commented-out code blocks
- Magic numbers without named constants
- Functions longer than 50 lines (break them up)
- Files longer than 300 lines (split into modules)

### Code I Want to See

- Type hints on every Python function signature
- Docstrings on every service function
- JSDoc on every React component
- Meaningful variable names (not `data`, `temp`, `x`)
- Early returns to avoid deep nesting
- Consistent error messages that help users fix issues
- Loading skeletons that match the content shape
- Smooth 200-300ms transitions on interactive elements

---

## 🔄 SELF-IMPROVEMENT PROTOCOL

As you build, update this file:

1. **After resolving a tricky bug**: Add it to the Debugging Guide table
2. **After making an architectural decision**: Document WHY in the relevant section
3. **After discovering a library quirk**: Add a note in the conventions section
4. **After completing a phase**: Check off the verification items and note any deviations from the plan

This file should grow as the project grows. A future Claude Code session should be able to read ONLY this file and understand the entire project deeply enough to make changes confidently.

---

## 📝 ENVIRONMENT VARIABLES REFERENCE

```env
# App
APP_NAME=iYash
APP_URL=http://localhost
SECRET_KEY=generate-a-random-64-char-string

# Database
DATABASE_URL=sqlite:///./iyash.db

# JWT
JWT_SECRET=generate-another-random-64-char-string
JWT_ACCESS_EXPIRE_MINUTES=15
JWT_REFRESH_EXPIRE_DAYS=7

# OAuth — Google
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_REDIRECT_URI=http://localhost/api/auth/google/callback

# OAuth — GitHub
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=
GITHUB_REDIRECT_URI=http://localhost/api/auth/github/callback

# File Storage
UPLOAD_DIR=./uploads
MAX_UPLOAD_SIZE_MB=500

# Frontend
VITE_API_URL=http://localhost/api
VITE_APP_NAME=iYash
```

---

> **Remember**: This project goes on a resume. Every component, every endpoint, every animation should reflect that. Build it like you're proud of it.

---

## 🔐 SECURITY AUDIT — 2026-07-12 (READ BEFORE NEXT PHASE)

A focused security review ran on 2026-07-12. The backend is, on the whole, well-built (see "verified-solid" below). One critical issue and a few hardening items remain.

### 🟠 Resolved — placeholder secrets were tracked in git (fixed 2026-07-12)

`backend/.env` had been **tracked in git** (HEAD + 2 history commits, pushed to `github.com/yash2484/iYash`), exposing `SECRET_KEY` and `JWT_SECRET`. Owner confirmed these were **placeholder dev values, not real secrets** — so this was a hygiene issue, not a live auth-bypass. `backend/iyash.db` (SQLite, seed-admin bcrypt hash) was also tracked.

**Fixed and committed 2026-07-12:**
- `git rm --cached backend/.env backend/iyash.db` — both untracked; `.gitignore` already covers `.env` + `*.db`, so they stay out. Working copies remain on disk (app still runs).
- Regenerated `SECRET_KEY` + `JWT_SECRET` in the local (untracked) `.env` with fresh `secrets.token_hex(32)` values.

**Standing rules (don't regress):**
- `.env` stays untracked; `.env.example` is the committed template (placeholders only). Never commit a real secret.
- Old placeholder values remain in git history. Because they were never real, a history purge is **not required**. If a *real* secret is ever committed in future: rotate it AND purge history (`git filter-repo`/BFG + force-push) — the force-push needs explicit owner approval (guardrail).
- Production must set strong `SECRET_KEY`/`JWT_SECRET` via the environment / untracked `.env` only.

### ✅ Verified solid (no action needed — do not re-audit these)
- JWT: HS256 with `algorithms=["HS256"]` pinned on decode (no alg-confusion / `none` attack). Passwords: bcrypt via passlib.
- Authorization: every `/api/admin/*` route depends on `require_admin` (checks `is_admin`); public routes use `get_current_user_optional`.
- Path traversal: `file_service.resolve_path` normalizes with `os.path.abspath` + `os.path.commonpath` and rejects escapes from `UPLOAD_DIR`; download paths come from the DB, not user input; stored names are `uuid4_<sanitized>`.
- CORS: fixed allowlist (localhost + `APP_URL`), not a wildcard. OAuth: CSRF-protected via `state` cookie (`httponly`, `samesite=lax`, 300s). Login/register are rate-limited. No SQL injection (SQLAlchemy ORM, bound params).

### 🟡 Hardening TODO — DO THESE next time iYash is the active project (deferred by owner 2026-07-12)

All three are safe, isolated, and low-risk. Do them TDD-style and run `cd backend && python -m pytest` after each — the full suite must stay green. Precise specs so this can be picked up cold:

**H1 — JWT token-type confusion.** `utils/security.py::decode_token` does not verify the `type` claim, so a long-lived *refresh* token (7-day) is currently accepted as an *access* bearer on every protected route. Access tokens must be the only tokens that authenticate API calls.
  - File: `backend/app/api/deps.py`.
  - In `get_current_user`, right after `payload = decode_token(credentials.credentials)` (before reading `sub`), add:
    `if payload.get("type") != "access": raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={"detail": "Wrong token type", "code": "INVALID_TOKEN"})`
  - In `get_current_user_optional`, after decoding, add: `if payload.get("type") != "access": return None`.
  - Do NOT add the check inside `decode_token` — it is also used to validate refresh tokens in `services/auth_service.py::refresh_token_pair` (which expects `type == "refresh"`). Confirm that path still works.
  - Verify: `pytest backend/tests/test_auth_routes.py` stays green (refresh flow intact); add a test that a refresh token used as a bearer on `GET /api/auth/me` returns 401.

**H2 — Seed admin default password.** `config.py::SEED_ADMIN_PASSWORD = "changeme123"` is guessable. If `seed.py` runs anywhere without the env override, `admin@iyash.local` is takeable.
  - Fix in `backend/seed.py`: refuse to seed the admin when `app_env != "dev"` and `SEED_ADMIN_PASSWORD` is unset or still equals the default — raise with a clear message. (Keep the convenient default for local dev only.) Optionally set `must_change_password=True` on the seeded admin.
  - Verify: seeding under a non-dev env with the default → raises; with an explicit strong password → succeeds.

**H3 — Rate-limit `POST /api/auth/refresh`.** `routes/auth.py` rate-limits `login` and `register` but not `refresh`, leaving refresh-token guessing unthrottled.
  - Fix: add `@limiter.limit("10/minute")` to the `refresh` handler (and the `request: Request` param slowapi requires), mirroring the existing `login` decorator.
  - Verify: `pytest backend/tests/test_auth_routes.py`; the 11th refresh within a minute → 429.

*Audit artifacts and the cross-project version live in the session scratchpad `SECURITY-AUDIT-2026-07-12.md`.*