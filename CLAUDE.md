# CLAUDE.md — iYash App Store

> Entry point for Claude Code on this project. Area conventions live in nested files that load when you work in that folder:
> `backend/CLAUDE.md`, `frontend/CLAUDE.md` (design system + React conventions), `cli/CLAUDE.md`.
> Remaining build order + per-phase verification: `docs/build-order.md`. Phase specs/plans: `docs/superpowers/`.

---

## 🧠 WHAT THIS PROJECT IS

iYash is a **personal app store** — a full-stack web application where a single admin (Yash) publishes apps he builds (web apps, mobile APKs/PWAs, CLI tools), and his friends can browse, download, review, and rate them.

**It is NOT** a marketplace, not multi-vendor, not a SaaS. It's a polished portfolio-grade project that should feel like a real app store but serves one developer's catalog.

**The name "iYash" is a placeholder.** The real name is stored in the `APP_NAME` environment variable. Never hardcode "iYash" in UI strings — always reference the env var or config.

---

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

---

## 📁 WHERE THINGS LIVE — decision framework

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

Put area-specific notes in that area's nested `CLAUDE.md`, not here.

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
