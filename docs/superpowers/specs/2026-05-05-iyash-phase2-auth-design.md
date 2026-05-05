# iYash — Phase 2: Backend Auth Design

**Date:** 2026-05-05
**Scope:** Authentication & authorization layer for the iYash backend — local JWT auth, OAuth (Google + GitHub) implemented structurally, rate limiting, and complete test coverage.

---

## Goal

Stand up the full auth surface so that a friend can:

1. Register with email + password → receive an access + refresh token
2. Log in with email + password → receive a fresh token pair
3. Refresh an expired access token using a valid refresh token
4. Hit `/api/auth/me` with a Bearer token to read their profile
5. Optionally sign in via Google or GitHub (flows wired structurally; real client IDs come later)

The first user to register automatically becomes the admin.

---

## What Phase 2 Delivers

### Endpoints (rate limits in parens)

| Method | Path | Purpose | Rate limit |
|---|---|---|---|
| POST | `/api/auth/register` | Create account, return token pair | 3/min/IP |
| POST | `/api/auth/login` | Email + password → token pair | 5/min/IP |
| POST | `/api/auth/refresh` | Refresh token → new token pair | none |
| POST | `/api/auth/logout` | Stateless 204; client deletes tokens | none |
| GET | `/api/auth/me` | Returns current user (protected) | none |
| GET | `/api/auth/google/login` | 302 → Google OAuth consent screen | none |
| GET | `/api/auth/google/callback?code=…` | Exchange code → user → token pair | none |
| GET | `/api/auth/github/login` | 302 → GitHub OAuth consent screen | none |
| GET | `/api/auth/github/callback?code=…` | Exchange code → user → token pair | none |

### Files

- **New:** `backend/app/schemas/auth.py` — `LoginRequest`, `RefreshRequest`, `TokenPair`, `OAuthUserInfo`
- **Implement:** `backend/app/services/auth_service.py` — was a stub
- **Implement:** `backend/app/api/routes/auth.py` — was a stub
- **Implement:** `backend/app/utils/oauth.py` — was a stub
- **Implement:** `backend/app/middleware/rate_limiter.py` — was a stub
- **Modify:** `backend/app/main.py` — wire up the limiter and 429 handler
- **Modify:** `backend/app/schemas/__init__.py` — export new auth schemas
- **Modify:** `backend/requirements.txt` — add `respx==0.21.1` for OAuth tests
- **New tests:** `backend/tests/test_auth_service.py`, `backend/tests/test_auth_routes.py`, `backend/tests/test_oauth.py`

---

## Architecture

```
       ┌────────────────────────────────────────────────┐
       │              api/routes/auth.py                │
       │  (thin handlers, parse → call service → reply) │
       └─────────────────────┬──────────────────────────┘
                             │
       ┌─────────────────────┴───────────────────────────┐
       │           services/auth_service.py              │
       │  register_user, authenticate_user,              │
       │  create_token_pair, refresh_token_pair,         │
       │  get_or_create_oauth_user                       │
       └────────┬───────────────────────────────┬────────┘
                │                               │
       ┌────────┴─────────┐           ┌─────────┴──────────┐
       │ utils/security.py │           │   utils/oauth.py    │
       │ (JWT + bcrypt —   │           │ (provider URL +     │
       │  Phase 1)         │           │  code exchange)     │
       └──────────────────┘            └─────────────────────┘
```

**Layering rule (from CLAUDE.md):** routes contain no DB queries or business logic; services own all of it; routes only parse, dispatch, and return.

---

## Service Layer — Behavior Spec

### `register_user(db, data: UserCreate) -> User`

1. If `db.query(User).filter(User.email == data.email).first()` exists → raise `HTTPException(409, code=EMAIL_TAKEN)`
2. If `db.query(User).filter(User.username == data.username).first()` exists → raise `HTTPException(409, code=USERNAME_TAKEN)`
3. Hash the password via `hash_password()`
4. **First-user-is-admin:** if `db.query(User).count() == 0`, set `is_admin=True`; otherwise `False`
5. Insert, commit, refresh, return the user

### `authenticate_user(db, email: str, password: str) -> User`

1. Look up user by email
2. If not found OR `verify_password(password, user.hashed_password)` is `False` → raise `HTTPException(401, code=INVALID_CREDENTIALS)`. Same error in both cases (no user enumeration leak)
3. If user has no `hashed_password` (OAuth-only account) → raise `HTTPException(401, code=USE_OAUTH_LOGIN)`
4. Return the user

### `create_token_pair(user: User) -> TokenPair`

Pure function (no DB). Calls `create_access_token({"sub": str(user.id)})` and `create_refresh_token({"sub": str(user.id)})`. Returns `TokenPair(access_token, refresh_token, token_type="bearer", user=UserResponse.from_orm(user))`.

### `refresh_token_pair(db, refresh_token: str) -> TokenPair`

1. `payload = decode_token(refresh_token)` — already raises 401 on invalid/expired
2. If `payload["type"] != "refresh"` → raise `HTTPException(401, code=INVALID_TOKEN_TYPE)`
3. Look up user by `payload["sub"]`; if missing → 401, code `USER_NOT_FOUND`
4. Return `create_token_pair(user)` — fresh access **and** fresh refresh (rotation)

### `get_or_create_oauth_user(db, provider: str, oauth_id: str, email: str, username: str, avatar_url: str | None) -> User`

Account-linking rules — checked in order, first match wins:

1. **Existing OAuth account:** `User.oauth_provider == provider AND oauth_id == oauth_id` → return that user
2. **Email match (linking):** `User.email == email` and that user has no `oauth_provider` set → attach `provider` + `oauth_id` to the existing user, commit, return it
3. **New user:** create a fresh user with `oauth_provider`, `oauth_id`, `email`, `username` (suffix `_2`, `_3`, … if taken), `avatar_url`, `hashed_password=None`. First-user-is-admin rule applies here too.

---

## Routes — Request / Response Contracts

All errors follow `{"detail": "...", "code": "MACHINE_CODE"}` per CLAUDE.md.

### `POST /api/auth/register`

```json
// Request
{ "username": "yash", "email": "yash@example.com", "password": "test1234" }
// 201
{ "access_token": "...", "refresh_token": "...", "token_type": "bearer", "user": { "id": 1, "username": "yash", "email": "yash@example.com", "is_admin": true, ... } }
// 409 — EMAIL_TAKEN | USERNAME_TAKEN
// 422 — Pydantic validation (e.g. invalid email)
// 429 — over rate limit
```

Password validation: Pydantic `Field(min_length=8)` on the existing `UserCreate.password`.

### `POST /api/auth/login`

```json
// Request
{ "email": "yash@example.com", "password": "test1234" }
// 200 — same shape as /register
// 401 — INVALID_CREDENTIALS | USE_OAUTH_LOGIN
// 429 — over rate limit
```

### `POST /api/auth/refresh`

```json
// Request
{ "refresh_token": "..." }
// 200
{ "access_token": "...", "refresh_token": "...", "token_type": "bearer", "user": {...} }
// 401 — INVALID_TOKEN | INVALID_TOKEN_TYPE | USER_NOT_FOUND
```

### `POST /api/auth/logout`

Stateless. Always returns `204 No Content`. The client is responsible for forgetting the tokens. (We document this contract clearly so a future denylist-based logout is a non-breaking change.)

### `GET /api/auth/me`

Protected by `Depends(get_current_user)`. Returns `UserResponse`. 401 if no/invalid token.

### OAuth — `/api/auth/{provider}/login`

302 redirect to the provider's authorize URL with:
- `client_id`, `redirect_uri`, `response_type=code`, `scope` (Google: `openid email profile`; GitHub: `read:user user:email`)
- `state` — random 32-byte hex token, set as a short-lived (5 min) `oauth_state` HttpOnly cookie

If the provider's `CLIENT_ID` env var is empty → 503 with `code=OAUTH_NOT_CONFIGURED` so the failure is clean and obvious.

### OAuth — `/api/auth/{provider}/callback`

1. Pull `code` and `state` from query string
2. Read `oauth_state` cookie; if missing or `!= state` → 400, code `OAUTH_STATE_MISMATCH`
3. Clear the cookie
4. Call `exchange_{provider}_code(code)` → returns an `OAuthUserInfo(provider, oauth_id, email, username, avatar_url)`
5. `get_or_create_oauth_user(...)` → user
6. `create_token_pair(user)` → JSON response (Phase 4/5 will switch this to a frontend redirect with tokens in URL fragment)

OAuth exchange errors → 502, code `OAUTH_EXCHANGE_FAILED`, with the upstream error in `detail` for debugging.

---

## OAuth Utilities — `backend/app/utils/oauth.py`

```python
def build_google_authorize_url(state: str) -> str: ...
async def exchange_google_code(code: str) -> OAuthUserInfo: ...
def build_github_authorize_url(state: str) -> str: ...
async def exchange_github_code(code: str) -> OAuthUserInfo: ...
```

### Google flow

1. POST `https://oauth2.googleapis.com/token` with `code`, `client_id`, `client_secret`, `redirect_uri`, `grant_type=authorization_code` → access token
2. GET `https://openidconnect.googleapis.com/v1/userinfo` with `Authorization: Bearer <token>` → `{ sub, email, name, picture }`
3. Map to `OAuthUserInfo(provider="google", oauth_id=sub, email, username=email_local_part_or_name, avatar_url=picture)`

### GitHub flow

1. POST `https://github.com/login/oauth/access_token` with `Accept: application/json`, `code`, `client_id`, `client_secret`, `redirect_uri` → access token
2. GET `https://api.github.com/user` with `Authorization: Bearer <token>` → `{ id, login, name, avatar_url }`
3. GET `https://api.github.com/user/emails` → primary verified email (GitHub doesn't always include email on `/user`)
4. Map to `OAuthUserInfo(provider="github", oauth_id=str(id), email, username=login, avatar_url)`

Use `httpx.AsyncClient(timeout=10.0)` for all calls. Wrap in try/except → raise `HTTPException(502, code=OAUTH_EXCHANGE_FAILED)` on any HTTP or JSON error.

---

## Rate Limiter — `backend/app/middleware/rate_limiter.py`

```python
from slowapi import Limiter
from slowapi.util import get_remote_address
limiter = Limiter(key_func=get_remote_address)
```

In `main.py`:

```python
from slowapi.errors import RateLimitExceeded
from slowapi import _rate_limit_exceeded_handler
from app.middleware.rate_limiter import limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
```

Per-route decorators:

```python
@router.post("/register")
@limiter.limit("3/minute")
async def register(request: Request, ...): ...

@router.post("/login")
@limiter.limit("5/minute")
async def login(request: Request, ...): ...
```

slowapi requires `request: Request` to be the first parameter on rate-limited endpoints — handlers must include it.

---

## Schemas — `backend/app/schemas/auth.py`

```python
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class RefreshRequest(BaseModel):
    refresh_token: str

class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse

class OAuthUserInfo(BaseModel):
    provider: str           # "google" | "github"
    oauth_id: str
    email: EmailStr
    username: str
    avatar_url: str | None = None
```

`UserCreate` already lives in `schemas/user.py`; we add `min_length=8` to its `password` field.

---

## Tests

### `tests/test_auth_service.py` (TDD — write first, fail, then implement)

- `test_register_first_user_becomes_admin` — register, assert `is_admin is True`
- `test_register_second_user_is_not_admin` — register two users, assert second has `is_admin is False`
- `test_register_duplicate_email_raises_409` — `pytest.raises(HTTPException) ... .value.status_code == 409` and `code == "EMAIL_TAKEN"`
- `test_register_duplicate_username_raises_409` — same but `USERNAME_TAKEN`
- `test_authenticate_correct_password_returns_user`
- `test_authenticate_wrong_password_raises_401_invalid_credentials`
- `test_authenticate_unknown_email_raises_401_invalid_credentials` (same code — no enumeration)
- `test_authenticate_oauth_only_user_raises_use_oauth_login`
- `test_create_token_pair_returns_decodable_tokens`
- `test_refresh_token_pair_rotates_tokens` — assert old refresh + access decode fine, new pair issued
- `test_refresh_with_access_token_raises_invalid_token_type`
- `test_refresh_with_invalid_token_raises_401`
- `test_get_or_create_oauth_user_returns_existing_match`
- `test_get_or_create_oauth_user_links_to_existing_email`
- `test_get_or_create_oauth_user_creates_new_with_username_suffix_on_conflict`

A `db_session` fixture (in `tests/conftest.py`) creates an in-memory SQLite, runs `Base.metadata.create_all`, yields a session, and rolls back per test.

### `tests/test_auth_routes.py` (FastAPI `TestClient`)

- `test_register_login_me_happy_path` — full flow, assert `/me` returns the registered user
- `test_register_returns_409_on_duplicate_email`
- `test_login_returns_401_on_wrong_password`
- `test_refresh_endpoint_returns_new_pair`
- `test_me_without_token_returns_401`
- `test_logout_returns_204`
- `test_login_rate_limit_triggers_429` — 6 rapid logins from same client, 6th returns 429

For rate-limit tests, slowapi reads the IP from `request.client.host`; the `TestClient`'s default IP is `testclient`, so all calls share a bucket. We use a dedicated `Limiter` per test by overriding `app.state.limiter` if needed.

### `tests/test_oauth.py` (`respx` to mock `httpx`)

- `test_build_google_authorize_url_includes_state` — substring assertions
- `test_build_github_authorize_url_includes_state`
- `test_exchange_google_code_returns_oauth_user_info` — mock token + userinfo endpoints
- `test_exchange_github_code_returns_oauth_user_info` — mock token + user + emails endpoints
- `test_exchange_google_code_raises_502_on_token_endpoint_error`
- `test_google_callback_creates_user_and_returns_token_pair` — full route test, mocked HTTP, assert user persisted

---

## Verification (after Phase 2)

```bash
cd backend
pytest tests/ -v   # should report 7 (Phase 1) + ~25 (Phase 2) = ~32 passed
uvicorn app.main:app --reload
```

Manual smoke test:

```bash
# Register
curl -X POST localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username":"yash","email":"yash@example.com","password":"test1234"}'
# → {"access_token":"...","refresh_token":"...","user":{...,"is_admin":true}}

# Login
curl -X POST localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"yash@example.com","password":"test1234"}'
# → fresh token pair

# Me
curl localhost:8000/api/auth/me -H "Authorization: Bearer <access>"
# → user JSON
```

OAuth verification is deferred until real `GOOGLE_CLIENT_ID` / `GITHUB_CLIENT_ID` are populated. Until then, hitting `/api/auth/google/login` returns `503 OAUTH_NOT_CONFIGURED`.

---

## Out of Scope (Future Phases)

- Token denylist / revocable logout (Phase 9 if needed)
- Email verification on registration (Phase 9)
- Password reset flow (Phase 9)
- Real OAuth credentials and end-to-end provider testing (deferred per user — wired in later)
- Frontend redirect-with-token flow on OAuth callback (Phase 4/5)
- Per-user rate limits or DB-backed limiter store (current is in-memory, fine for personal scale)
