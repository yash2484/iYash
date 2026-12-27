# Security audit, 2026-07-12

Moved from `CLAUDE.md`.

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
