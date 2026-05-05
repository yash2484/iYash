# iYash Phase 2 — Backend Auth Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the full authentication surface for iYash — register/login/refresh/logout/me, structurally complete OAuth (Google + GitHub), and slowapi rate limiting — all behind a TDD'd service layer.

**Architecture:** Strict layered architecture per CLAUDE.md. Routes parse + dispatch only. `auth_service` owns all DB queries and business logic. `utils/oauth.py` owns provider HTTP + URL building. `middleware/rate_limiter.py` owns the slowapi `Limiter` instance. Tests use an in-memory SQLite via a `db_session` fixture, FastAPI `TestClient`, and `respx` to mock OAuth provider HTTP.

**Tech Stack:** FastAPI 0.115, SQLAlchemy 2.0, pydantic v2, python-jose, passlib[bcrypt], slowapi 0.1.9, httpx 0.27.2, respx 0.21.1, pytest 8.3.

---

## File Map

```
backend/
├── app/
│   ├── main.py                                # MODIFY — register limiter + 429 handler
│   ├── api/routes/auth.py                     # IMPLEMENT — 9 routes
│   ├── services/auth_service.py               # IMPLEMENT — 5 functions
│   ├── utils/oauth.py                         # IMPLEMENT — 4 functions
│   ├── middleware/rate_limiter.py             # IMPLEMENT — Limiter instance
│   ├── schemas/
│   │   ├── auth.py                            # CREATE — LoginRequest, RefreshRequest, TokenPair, OAuthUserInfo
│   │   ├── user.py                            # MODIFY — password min_length=8
│   │   └── __init__.py                        # MODIFY — re-export auth schemas
│   └── config.py                              # (no changes — env vars already present)
├── requirements.txt                           # MODIFY — add respx
└── tests/
    ├── conftest.py                            # CREATE — db_session + client fixtures
    ├── test_auth_service.py                   # CREATE — TDD service layer
    ├── test_auth_routes.py                    # CREATE — TestClient route tests
    └── test_oauth.py                          # CREATE — respx-mocked OAuth tests
```

---

## Task 1: Test Infrastructure + New Dependency

**Files:**
- Modify: `backend/requirements.txt`
- Create: `backend/pytest.ini`
- Create: `backend/tests/conftest.py`

- [ ] **Step 1: Add respx to `backend/requirements.txt`**

Append this line to `backend/requirements.txt`:

```
respx==0.21.1
```

- [ ] **Step 2: Install the new dependency**

```powershell
cd backend
pip install respx==0.21.1
```

- [ ] **Step 3: Create `backend/pytest.ini` for pytest-asyncio config**

```ini
[pytest]
asyncio_mode = auto
```

- [ ] **Step 4: Write `backend/tests/conftest.py`**

```python
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def db_session():
    """Fresh in-memory SQLite per test, all tables created, rolled back at end."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session):
    """TestClient with get_db overridden to use the per-test in-memory session.
    Disables rate limiting by default (re-enable per test that needs it)."""
    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db

    # Disable rate limiting for normal tests; enable per-test where needed
    if hasattr(app.state, "limiter"):
        app.state.limiter.enabled = False
        app.state.limiter.reset()

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
    if hasattr(app.state, "limiter"):
        app.state.limiter.enabled = True
```

- [ ] **Step 5: Verify Phase 1 tests still pass with the new conftest**

```powershell
cd backend
pytest tests/test_security.py -v
```

Expected: `7 passed`.

- [ ] **Step 6: Commit**

```bash
git add backend/requirements.txt backend/pytest.ini backend/tests/conftest.py
git commit -m "test: add respx dep, pytest-asyncio config, fixtures (db_session, client)"
```

---

## Task 2: Auth Schemas + UserCreate Tightening

**Files:**
- Create: `backend/app/schemas/auth.py`
- Modify: `backend/app/schemas/user.py`
- Modify: `backend/app/schemas/__init__.py`

- [ ] **Step 1: Write `backend/app/schemas/auth.py`**

```python
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr
from app.schemas.user import UserResponse


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshRequest(BaseModel):
    refresh_token: str


class TokenPair(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse


class OAuthUserInfo(BaseModel):
    provider: str
    oauth_id: str
    email: EmailStr
    username: str
    avatar_url: Optional[str] = None
```

- [ ] **Step 2: Tighten `backend/app/schemas/user.py` — add `min_length=8` to password**

Open `backend/app/schemas/user.py`. Replace the existing `UserCreate` class with:

```python
class UserCreate(UserBase):
    password: str = Field(min_length=8)
```

Add `Field` to the imports at the top of the file:

```python
from pydantic import BaseModel, ConfigDict, EmailStr, Field
```

- [ ] **Step 3: Re-export new auth schemas from `backend/app/schemas/__init__.py`**

Append to the existing `backend/app/schemas/__init__.py`:

```python
from app.schemas.auth import LoginRequest, RefreshRequest, TokenPair, OAuthUserInfo

__all__ += ["LoginRequest", "RefreshRequest", "TokenPair", "OAuthUserInfo"]
```

- [ ] **Step 4: Verify schemas import without errors**

```powershell
cd backend
python -c "from app.schemas import LoginRequest, TokenPair, OAuthUserInfo, UserCreate; UserCreate(username='x', email='a@b.com', password='12345678'); print('OK')"
```

Expected: `OK`

- [ ] **Step 5: Verify password min_length validation works**

```powershell
python -c "
from pydantic import ValidationError
from app.schemas import UserCreate
try:
    UserCreate(username='x', email='a@b.com', password='short')
    print('FAIL — should have raised')
except ValidationError:
    print('OK — short password rejected')
"
```

Expected: `OK — short password rejected`

- [ ] **Step 6: Commit**

```bash
git add backend/app/schemas/
git commit -m "feat: add auth schemas (LoginRequest, RefreshRequest, TokenPair, OAuthUserInfo)"
```

---

## Task 3: `auth_service.register_user` (TDD)

**Files:**
- Create/Modify: `backend/tests/test_auth_service.py`
- Modify: `backend/app/services/auth_service.py`

- [ ] **Step 1: Write the failing tests in `backend/tests/test_auth_service.py`**

```python
import pytest
from fastapi import HTTPException
from app.services import auth_service
from app.schemas import UserCreate
from app.models import User


def test_register_first_user_becomes_admin(db_session):
    data = UserCreate(username="yash", email="yash@example.com", password="test1234")
    user = auth_service.register_user(db_session, data)
    assert user.id is not None
    assert user.username == "yash"
    assert user.email == "yash@example.com"
    assert user.is_admin is True
    assert user.hashed_password is not None
    assert user.hashed_password != "test1234"


def test_register_second_user_is_not_admin(db_session):
    auth_service.register_user(
        db_session, UserCreate(username="first", email="first@example.com", password="test1234")
    )
    second = auth_service.register_user(
        db_session, UserCreate(username="second", email="second@example.com", password="test1234")
    )
    assert second.is_admin is False


def test_register_duplicate_email_raises_409(db_session):
    auth_service.register_user(
        db_session, UserCreate(username="a", email="dup@example.com", password="test1234")
    )
    with pytest.raises(HTTPException) as exc:
        auth_service.register_user(
            db_session, UserCreate(username="b", email="dup@example.com", password="test1234")
        )
    assert exc.value.status_code == 409
    assert exc.value.detail["code"] == "EMAIL_TAKEN"


def test_register_duplicate_username_raises_409(db_session):
    auth_service.register_user(
        db_session, UserCreate(username="dup", email="a@example.com", password="test1234")
    )
    with pytest.raises(HTTPException) as exc:
        auth_service.register_user(
            db_session, UserCreate(username="dup", email="b@example.com", password="test1234")
        )
    assert exc.value.status_code == 409
    assert exc.value.detail["code"] == "USERNAME_TAKEN"
```

- [ ] **Step 2: Run tests to confirm they fail**

```powershell
cd backend
pytest tests/test_auth_service.py -v
```

Expected: 4 errors with `AttributeError: module 'app.services.auth_service' has no attribute 'register_user'` (or similar — the stub file has no `register_user`).

- [ ] **Step 3: Implement `register_user` in `backend/app/services/auth_service.py`**

Replace the entire contents of `backend/app/services/auth_service.py` with:

```python
"""Auth service — Phase 2: register, authenticate, refresh tokens, OAuth account linking."""
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import User
from app.schemas import UserCreate
from app.utils.security import hash_password


def register_user(db: Session, data: UserCreate) -> User:
    """Create a new local-auth user. First user becomes admin.

    Raises:
        HTTPException 409 EMAIL_TAKEN / USERNAME_TAKEN on conflict.
    """
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"detail": "Email already registered", "code": "EMAIL_TAKEN"},
        )
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"detail": "Username already taken", "code": "USERNAME_TAKEN"},
        )

    is_first_user = db.query(User).count() == 0
    user = User(
        username=data.username,
        email=data.email,
        hashed_password=hash_password(data.password),
        is_admin=is_first_user,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
```

- [ ] **Step 4: Run tests to confirm they pass**

```powershell
pytest tests/test_auth_service.py -v
```

Expected: `4 passed`.

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/auth_service.py backend/tests/test_auth_service.py
git commit -m "feat(auth): register_user with first-user-admin (TDD)"
```

---

## Task 4: `auth_service.authenticate_user` (TDD)

**Files:**
- Modify: `backend/tests/test_auth_service.py`
- Modify: `backend/app/services/auth_service.py`

- [ ] **Step 1: Append failing tests to `backend/tests/test_auth_service.py`**

```python
def test_authenticate_correct_password_returns_user(db_session):
    auth_service.register_user(
        db_session, UserCreate(username="yash", email="yash@example.com", password="test1234")
    )
    user = auth_service.authenticate_user(db_session, "yash@example.com", "test1234")
    assert user.email == "yash@example.com"


def test_authenticate_wrong_password_raises_401(db_session):
    auth_service.register_user(
        db_session, UserCreate(username="yash", email="yash@example.com", password="test1234")
    )
    with pytest.raises(HTTPException) as exc:
        auth_service.authenticate_user(db_session, "yash@example.com", "WRONG")
    assert exc.value.status_code == 401
    assert exc.value.detail["code"] == "INVALID_CREDENTIALS"


def test_authenticate_unknown_email_raises_401_invalid_credentials(db_session):
    with pytest.raises(HTTPException) as exc:
        auth_service.authenticate_user(db_session, "nope@example.com", "anything12")
    assert exc.value.status_code == 401
    assert exc.value.detail["code"] == "INVALID_CREDENTIALS"


def test_authenticate_oauth_only_user_raises_use_oauth_login(db_session):
    user = User(
        username="oauthonly",
        email="oauth@example.com",
        hashed_password=None,
        oauth_provider="google",
        oauth_id="g-12345",
    )
    db_session.add(user)
    db_session.commit()
    with pytest.raises(HTTPException) as exc:
        auth_service.authenticate_user(db_session, "oauth@example.com", "anything12")
    assert exc.value.status_code == 401
    assert exc.value.detail["code"] == "USE_OAUTH_LOGIN"
```

- [ ] **Step 2: Run tests to confirm they fail**

```powershell
pytest tests/test_auth_service.py -v -k authenticate
```

Expected: 4 errors with `AttributeError: ... has no attribute 'authenticate_user'`.

- [ ] **Step 3: Append `authenticate_user` to `backend/app/services/auth_service.py`**

Add at the bottom of the file (also add `verify_password` to the existing import from `app.utils.security`):

```python
from app.utils.security import hash_password, verify_password


def authenticate_user(db: Session, email: str, password: str) -> User:
    """Look up a user by email and verify their password.

    Raises:
        HTTPException 401 INVALID_CREDENTIALS for wrong email or password
            (single error code prevents user enumeration).
        HTTPException 401 USE_OAUTH_LOGIN if user has no local password.
    """
    user = db.query(User).filter(User.email == email).first()
    invalid = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"detail": "Invalid email or password", "code": "INVALID_CREDENTIALS"},
    )
    if not user:
        raise invalid
    if user.hashed_password is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "detail": "This account uses OAuth login. Sign in with your provider.",
                "code": "USE_OAUTH_LOGIN",
            },
        )
    if not verify_password(password, user.hashed_password):
        raise invalid
    return user
```

(Keep the original `from app.utils.security import hash_password` line; just expand it.)

- [ ] **Step 4: Run tests to confirm they pass**

```powershell
pytest tests/test_auth_service.py -v
```

Expected: `8 passed`.

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/auth_service.py backend/tests/test_auth_service.py
git commit -m "feat(auth): authenticate_user (TDD)"
```

---

## Task 5: `auth_service.create_token_pair` + `refresh_token_pair` (TDD)

**Files:**
- Modify: `backend/tests/test_auth_service.py`
- Modify: `backend/app/services/auth_service.py`

- [ ] **Step 1: Append failing tests to `backend/tests/test_auth_service.py`**

```python
from app.utils.security import decode_token, create_access_token


def test_create_token_pair_returns_decodable_tokens(db_session):
    user = auth_service.register_user(
        db_session, UserCreate(username="yash", email="yash@example.com", password="test1234")
    )
    pair = auth_service.create_token_pair(user)
    assert pair.token_type == "bearer"
    assert pair.user.id == user.id
    access_payload = decode_token(pair.access_token)
    refresh_payload = decode_token(pair.refresh_token)
    assert access_payload["sub"] == str(user.id)
    assert access_payload["type"] == "access"
    assert refresh_payload["sub"] == str(user.id)
    assert refresh_payload["type"] == "refresh"


def test_refresh_token_pair_rotates_tokens(db_session):
    user = auth_service.register_user(
        db_session, UserCreate(username="yash", email="yash@example.com", password="test1234")
    )
    original = auth_service.create_token_pair(user)
    rotated = auth_service.refresh_token_pair(db_session, original.refresh_token)
    assert rotated.access_token != original.access_token
    assert rotated.refresh_token != original.refresh_token
    assert rotated.user.id == user.id


def test_refresh_with_access_token_raises_invalid_token_type(db_session):
    user = auth_service.register_user(
        db_session, UserCreate(username="yash", email="yash@example.com", password="test1234")
    )
    access_only = create_access_token({"sub": str(user.id)})
    with pytest.raises(HTTPException) as exc:
        auth_service.refresh_token_pair(db_session, access_only)
    assert exc.value.status_code == 401
    assert exc.value.detail["code"] == "INVALID_TOKEN_TYPE"


def test_refresh_with_invalid_token_raises_401(db_session):
    with pytest.raises(HTTPException) as exc:
        auth_service.refresh_token_pair(db_session, "not.a.valid.token")
    assert exc.value.status_code == 401


def test_refresh_for_deleted_user_raises_user_not_found(db_session):
    user = auth_service.register_user(
        db_session, UserCreate(username="yash", email="yash@example.com", password="test1234")
    )
    pair = auth_service.create_token_pair(user)
    db_session.delete(user)
    db_session.commit()
    with pytest.raises(HTTPException) as exc:
        auth_service.refresh_token_pair(db_session, pair.refresh_token)
    assert exc.value.status_code == 401
    assert exc.value.detail["code"] == "USER_NOT_FOUND"
```

- [ ] **Step 2: Run tests to confirm they fail**

```powershell
pytest tests/test_auth_service.py -v -k "token_pair or refresh"
```

Expected: errors with `AttributeError: ... has no attribute 'create_token_pair' / 'refresh_token_pair'`.

- [ ] **Step 3: Append the two functions to `backend/app/services/auth_service.py`**

Add to the imports at the top:

```python
from app.schemas import TokenPair, UserResponse
from app.utils.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
```

(Replace the existing `from app.utils.security import hash_password, verify_password` line — don't keep both.)

Append at the bottom of the file:

```python
def create_token_pair(user: User) -> TokenPair:
    """Issue a fresh access + refresh token pair for the given user."""
    access = create_access_token({"sub": str(user.id)})
    refresh = create_refresh_token({"sub": str(user.id)})
    return TokenPair(
        access_token=access,
        refresh_token=refresh,
        token_type="bearer",
        user=UserResponse.model_validate(user),
    )


def refresh_token_pair(db: Session, refresh_token: str) -> TokenPair:
    """Validate a refresh token and rotate to a fresh pair.

    Raises:
        HTTPException 401 INVALID_TOKEN (from decode_token), INVALID_TOKEN_TYPE,
            or USER_NOT_FOUND.
    """
    payload = decode_token(refresh_token)
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"detail": "Wrong token type", "code": "INVALID_TOKEN_TYPE"},
        )
    user_id = payload.get("sub")
    user = db.query(User).filter(User.id == int(user_id)).first() if user_id else None
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"detail": "User not found", "code": "USER_NOT_FOUND"},
        )
    return create_token_pair(user)
```

- [ ] **Step 4: Run tests to confirm they pass**

```powershell
pytest tests/test_auth_service.py -v
```

Expected: `13 passed`.

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/auth_service.py backend/tests/test_auth_service.py
git commit -m "feat(auth): create_token_pair + refresh_token_pair with rotation (TDD)"
```

---

## Task 6: `auth_service.get_or_create_oauth_user` (TDD)

**Files:**
- Modify: `backend/tests/test_auth_service.py`
- Modify: `backend/app/services/auth_service.py`

- [ ] **Step 1: Append failing tests to `backend/tests/test_auth_service.py`**

```python
from app.schemas import OAuthUserInfo


def test_oauth_get_existing_account_returns_same_user(db_session):
    info = OAuthUserInfo(
        provider="google", oauth_id="g-1", email="x@example.com",
        username="x", avatar_url=None,
    )
    first = auth_service.get_or_create_oauth_user(db_session, info)
    second = auth_service.get_or_create_oauth_user(db_session, info)
    assert first.id == second.id


def test_oauth_links_to_existing_email_user(db_session):
    existing = auth_service.register_user(
        db_session, UserCreate(username="yash", email="yash@example.com", password="test1234")
    )
    info = OAuthUserInfo(
        provider="google", oauth_id="g-99", email="yash@example.com",
        username="yash_from_google", avatar_url="http://avatar/x.png",
    )
    user = auth_service.get_or_create_oauth_user(db_session, info)
    assert user.id == existing.id
    assert user.oauth_provider == "google"
    assert user.oauth_id == "g-99"


def test_oauth_creates_new_user_when_email_unknown(db_session):
    info = OAuthUserInfo(
        provider="github", oauth_id="gh-123", email="new@example.com",
        username="newuser", avatar_url=None,
    )
    user = auth_service.get_or_create_oauth_user(db_session, info)
    assert user.id is not None
    assert user.email == "new@example.com"
    assert user.oauth_provider == "github"
    assert user.hashed_password is None


def test_oauth_first_oauth_user_becomes_admin(db_session):
    info = OAuthUserInfo(
        provider="github", oauth_id="gh-1", email="first@example.com",
        username="first", avatar_url=None,
    )
    user = auth_service.get_or_create_oauth_user(db_session, info)
    assert user.is_admin is True


def test_oauth_username_conflict_appends_suffix(db_session):
    auth_service.register_user(
        db_session, UserCreate(username="taken", email="local@example.com", password="test1234")
    )
    info = OAuthUserInfo(
        provider="github", oauth_id="gh-2", email="oauth@example.com",
        username="taken", avatar_url=None,
    )
    user = auth_service.get_or_create_oauth_user(db_session, info)
    assert user.username == "taken_2"
```

- [ ] **Step 2: Run tests to confirm they fail**

```powershell
pytest tests/test_auth_service.py -v -k oauth
```

Expected: errors with `AttributeError: ... has no attribute 'get_or_create_oauth_user'`.

- [ ] **Step 3: Append `get_or_create_oauth_user` to `backend/app/services/auth_service.py`**

```python
def get_or_create_oauth_user(db: Session, info) -> User:
    """Look up or create a user from an OAuth provider's userinfo.

    Resolution order:
      1. Existing user with matching (provider, oauth_id) — return as-is.
      2. Existing local user with matching email and no oauth_provider — link.
      3. Otherwise — create a fresh user. First overall user becomes admin.

    `info` is an OAuthUserInfo schema (typed in callers).
    """
    existing = (
        db.query(User)
        .filter(User.oauth_provider == info.provider, User.oauth_id == info.oauth_id)
        .first()
    )
    if existing:
        return existing

    by_email = db.query(User).filter(User.email == info.email).first()
    if by_email and by_email.oauth_provider is None:
        by_email.oauth_provider = info.provider
        by_email.oauth_id = info.oauth_id
        if info.avatar_url and not by_email.avatar_url:
            by_email.avatar_url = info.avatar_url
        db.commit()
        db.refresh(by_email)
        return by_email

    username = info.username
    suffix = 2
    while db.query(User).filter(User.username == username).first():
        username = f"{info.username}_{suffix}"
        suffix += 1

    is_first_user = db.query(User).count() == 0
    user = User(
        username=username,
        email=info.email,
        hashed_password=None,
        oauth_provider=info.provider,
        oauth_id=info.oauth_id,
        avatar_url=info.avatar_url,
        is_admin=is_first_user,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
```

- [ ] **Step 4: Run tests to confirm they pass**

```powershell
pytest tests/test_auth_service.py -v
```

Expected: `18 passed`.

- [ ] **Step 5: Commit**

```bash
git add backend/app/services/auth_service.py backend/tests/test_auth_service.py
git commit -m "feat(auth): get_or_create_oauth_user with linking + suffix logic (TDD)"
```

---

## Task 7: Rate Limiter Middleware

**Files:**
- Modify: `backend/app/middleware/rate_limiter.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Replace `backend/app/middleware/rate_limiter.py`**

```python
"""Rate limiter middleware — Phase 2: slowapi integration."""
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
```

- [ ] **Step 2: Modify `backend/app/main.py` to register the limiter**

Open `backend/app/main.py`. Add these imports near the top, with the other imports:

```python
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from app.middleware.rate_limiter import limiter
```

After the `app = FastAPI(...)` block, before the CORS middleware, add:

```python
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
```

- [ ] **Step 3: Verify the app still imports**

```powershell
cd backend
python -c "from app.main import app; print(app.state.limiter)"
```

Expected: `<slowapi.extension.Limiter object at 0x...>`

- [ ] **Step 4: Verify Phase 1 tests still pass**

```powershell
pytest tests/ -v
```

Expected: `25 passed` (7 security + 18 auth_service).

- [ ] **Step 5: Commit**

```bash
git add backend/app/middleware/rate_limiter.py backend/app/main.py
git commit -m "feat(auth): wire slowapi limiter and 429 handler into FastAPI app"
```

---

## Task 8: Auth Routes — Register, Login, Refresh, Logout, Me

**Files:**
- Modify: `backend/app/api/routes/auth.py`
- Create: `backend/tests/test_auth_routes.py`

- [ ] **Step 1: Write failing tests in `backend/tests/test_auth_routes.py`**

```python
def _register(client, username="yash", email="yash@example.com", password="test1234"):
    return client.post(
        "/api/auth/register",
        json={"username": username, "email": email, "password": password},
    )


def test_register_returns_token_pair_and_user(client):
    r = _register(client)
    assert r.status_code == 201
    body = r.json()
    assert "access_token" in body
    assert "refresh_token" in body
    assert body["token_type"] == "bearer"
    assert body["user"]["email"] == "yash@example.com"
    assert body["user"]["is_admin"] is True


def test_register_short_password_returns_422(client):
    r = client.post(
        "/api/auth/register",
        json={"username": "x", "email": "x@example.com", "password": "short"},
    )
    assert r.status_code == 422


def test_register_duplicate_email_returns_409(client):
    _register(client)
    r = _register(client, username="other")
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "EMAIL_TAKEN"


def test_login_happy_path_returns_token_pair(client):
    _register(client)
    r = client.post(
        "/api/auth/login",
        json={"email": "yash@example.com", "password": "test1234"},
    )
    assert r.status_code == 200
    assert "access_token" in r.json()


def test_login_wrong_password_returns_401(client):
    _register(client)
    r = client.post(
        "/api/auth/login",
        json={"email": "yash@example.com", "password": "WRONG_PASSWORD"},
    )
    assert r.status_code == 401
    assert r.json()["detail"]["code"] == "INVALID_CREDENTIALS"


def test_refresh_returns_new_pair(client):
    reg = _register(client).json()
    r = client.post(
        "/api/auth/refresh",
        json={"refresh_token": reg["refresh_token"]},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["access_token"] != reg["access_token"]


def test_refresh_with_access_token_returns_401(client):
    reg = _register(client).json()
    r = client.post(
        "/api/auth/refresh",
        json={"refresh_token": reg["access_token"]},
    )
    assert r.status_code == 401
    assert r.json()["detail"]["code"] == "INVALID_TOKEN_TYPE"


def test_logout_returns_204(client):
    r = client.post("/api/auth/logout")
    assert r.status_code == 204


def test_me_with_valid_token_returns_user(client):
    reg = _register(client).json()
    token = reg["access_token"]
    r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == "yash@example.com"


def test_me_without_token_returns_401(client):
    r = client.get("/api/auth/me")
    assert r.status_code == 401
```

- [ ] **Step 2: Run tests to confirm they fail**

```powershell
cd backend
pytest tests/test_auth_routes.py -v
```

Expected: failures with 404 (routes not implemented yet).

- [ ] **Step 3: Replace `backend/app/api/routes/auth.py`**

```python
"""Auth routes — register, login, refresh, logout, me, OAuth (Phase 2)."""
from fastapi import APIRouter, Depends, Request, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.middleware.rate_limiter import limiter
from app.models import User
from app.schemas import (
    LoginRequest,
    RefreshRequest,
    TokenPair,
    UserCreate,
    UserResponse,
)
from app.services import auth_service

router = APIRouter()


@router.post("/register", response_model=TokenPair, status_code=status.HTTP_201_CREATED)
@limiter.limit("3/minute")
async def register(request: Request, data: UserCreate, db: Session = Depends(get_db)):
    user = auth_service.register_user(db, data)
    return auth_service.create_token_pair(user)


@router.post("/login", response_model=TokenPair)
@limiter.limit("5/minute")
async def login(request: Request, data: LoginRequest, db: Session = Depends(get_db)):
    user = auth_service.authenticate_user(db, data.email, data.password)
    return auth_service.create_token_pair(user)


@router.post("/refresh", response_model=TokenPair)
async def refresh(data: RefreshRequest, db: Session = Depends(get_db)):
    return auth_service.refresh_token_pair(db, data.refresh_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout():
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=UserResponse)
async def me(current_user: User = Depends(get_current_user)):
    return current_user
```

- [ ] **Step 4: Run tests to confirm they pass**

```powershell
pytest tests/test_auth_routes.py -v
```

Expected: `10 passed`.

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/routes/auth.py backend/tests/test_auth_routes.py
git commit -m "feat(auth): register/login/refresh/logout/me routes (TDD)"
```

---

## Task 9: Rate Limit Integration Test

**Files:**
- Modify: `backend/tests/test_auth_routes.py`

- [ ] **Step 1: Append a rate-limit test**

```python
def test_login_rate_limit_triggers_429(client):
    _register(client)
    # Re-enable limiter for this test only (fixture disabled it)
    from app.main import app
    app.state.limiter.enabled = True
    app.state.limiter.reset()
    try:
        last_status = None
        for _ in range(7):
            r = client.post(
                "/api/auth/login",
                json={"email": "yash@example.com", "password": "test1234"},
            )
            last_status = r.status_code
        assert last_status == 429
    finally:
        app.state.limiter.enabled = False
        app.state.limiter.reset()
```

- [ ] **Step 2: Run the test**

```powershell
pytest tests/test_auth_routes.py::test_login_rate_limit_triggers_429 -v
```

Expected: PASS.

- [ ] **Step 3: Commit**

```bash
git add backend/tests/test_auth_routes.py
git commit -m "test(auth): verify slowapi rate limit returns 429 on /login"
```

---

## Task 10: OAuth Utilities (TDD with respx)

**Files:**
- Modify: `backend/app/utils/oauth.py`
- Create: `backend/tests/test_oauth.py`

- [ ] **Step 1: Write failing tests in `backend/tests/test_oauth.py`**

```python
import pytest
import httpx
import respx
from fastapi import HTTPException
from app.utils import oauth


def test_build_google_authorize_url_includes_state_and_client_id(monkeypatch):
    monkeypatch.setattr(
        "app.utils.oauth.get_settings",
        lambda: type("S", (), {
            "GOOGLE_CLIENT_ID": "fake-google-client",
            "GOOGLE_REDIRECT_URI": "http://localhost/api/auth/google/callback",
        })(),
    )
    url = oauth.build_google_authorize_url(state="random-state-123")
    assert "client_id=fake-google-client" in url
    assert "state=random-state-123" in url
    assert "scope=openid+email+profile" in url or "scope=openid%20email%20profile" in url


def test_build_github_authorize_url_includes_state(monkeypatch):
    monkeypatch.setattr(
        "app.utils.oauth.get_settings",
        lambda: type("S", (), {
            "GITHUB_CLIENT_ID": "fake-github-client",
            "GITHUB_REDIRECT_URI": "http://localhost/api/auth/github/callback",
        })(),
    )
    url = oauth.build_github_authorize_url(state="abc")
    assert "client_id=fake-github-client" in url
    assert "state=abc" in url


@pytest.mark.asyncio
@respx.mock
async def test_exchange_google_code_returns_oauth_user_info(monkeypatch):
    monkeypatch.setattr(
        "app.utils.oauth.get_settings",
        lambda: type("S", (), {
            "GOOGLE_CLIENT_ID": "cid",
            "GOOGLE_CLIENT_SECRET": "csecret",
            "GOOGLE_REDIRECT_URI": "http://localhost/cb",
        })(),
    )
    respx.post("https://oauth2.googleapis.com/token").mock(
        return_value=httpx.Response(200, json={"access_token": "ya29.fake"})
    )
    respx.get("https://openidconnect.googleapis.com/v1/userinfo").mock(
        return_value=httpx.Response(200, json={
            "sub": "google-id-1", "email": "u@example.com",
            "name": "Real Name", "picture": "http://img/x.png",
        })
    )
    info = await oauth.exchange_google_code("fake-code")
    assert info.provider == "google"
    assert info.oauth_id == "google-id-1"
    assert info.email == "u@example.com"
    assert info.avatar_url == "http://img/x.png"


@pytest.mark.asyncio
@respx.mock
async def test_exchange_google_code_token_failure_raises_502(monkeypatch):
    monkeypatch.setattr(
        "app.utils.oauth.get_settings",
        lambda: type("S", (), {
            "GOOGLE_CLIENT_ID": "cid",
            "GOOGLE_CLIENT_SECRET": "csecret",
            "GOOGLE_REDIRECT_URI": "http://localhost/cb",
        })(),
    )
    respx.post("https://oauth2.googleapis.com/token").mock(
        return_value=httpx.Response(400, json={"error": "bad_code"})
    )
    with pytest.raises(HTTPException) as exc:
        await oauth.exchange_google_code("bad")
    assert exc.value.status_code == 502
    assert exc.value.detail["code"] == "OAUTH_EXCHANGE_FAILED"


@pytest.mark.asyncio
@respx.mock
async def test_exchange_github_code_returns_oauth_user_info(monkeypatch):
    monkeypatch.setattr(
        "app.utils.oauth.get_settings",
        lambda: type("S", (), {
            "GITHUB_CLIENT_ID": "cid",
            "GITHUB_CLIENT_SECRET": "csecret",
            "GITHUB_REDIRECT_URI": "http://localhost/cb",
        })(),
    )
    respx.post("https://github.com/login/oauth/access_token").mock(
        return_value=httpx.Response(200, json={"access_token": "gho_fake"})
    )
    respx.get("https://api.github.com/user").mock(
        return_value=httpx.Response(200, json={
            "id": 99, "login": "octocat", "name": "Octo Cat",
            "avatar_url": "http://gh/img.png",
        })
    )
    respx.get("https://api.github.com/user/emails").mock(
        return_value=httpx.Response(200, json=[
            {"email": "octo@example.com", "primary": True, "verified": True},
            {"email": "alt@example.com", "primary": False, "verified": True},
        ])
    )
    info = await oauth.exchange_github_code("fake-code")
    assert info.provider == "github"
    assert info.oauth_id == "99"
    assert info.email == "octo@example.com"
    assert info.username == "octocat"
    assert info.avatar_url == "http://gh/img.png"
```

- [ ] **Step 2: Run tests to confirm they fail**

```powershell
pytest tests/test_oauth.py -v
```

Expected: errors with `AttributeError: module 'app.utils.oauth' has no attribute 'build_google_authorize_url'`.

- [ ] **Step 3: Replace `backend/app/utils/oauth.py`**

```python
"""OAuth utilities — Google and GitHub provider integration (Phase 2)."""
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException, status

from app.config import get_settings
from app.schemas import OAuthUserInfo


GOOGLE_AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"

GITHUB_AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_URL = "https://github.com/login/oauth/access_token"
GITHUB_USER_URL = "https://api.github.com/user"
GITHUB_EMAILS_URL = "https://api.github.com/user/emails"


def _exchange_failed(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail={"detail": detail, "code": "OAUTH_EXCHANGE_FAILED"},
    )


def build_google_authorize_url(state: str) -> str:
    s = get_settings()
    params = {
        "client_id": s.GOOGLE_CLIENT_ID,
        "redirect_uri": s.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "access_type": "offline",
        "prompt": "consent",
    }
    return f"{GOOGLE_AUTHORIZE_URL}?{urlencode(params)}"


def build_github_authorize_url(state: str) -> str:
    s = get_settings()
    params = {
        "client_id": s.GITHUB_CLIENT_ID,
        "redirect_uri": s.GITHUB_REDIRECT_URI,
        "scope": "read:user user:email",
        "state": state,
    }
    return f"{GITHUB_AUTHORIZE_URL}?{urlencode(params)}"


async def exchange_google_code(code: str) -> OAuthUserInfo:
    s = get_settings()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            token_resp = await client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "code": code,
                    "client_id": s.GOOGLE_CLIENT_ID,
                    "client_secret": s.GOOGLE_CLIENT_SECRET,
                    "redirect_uri": s.GOOGLE_REDIRECT_URI,
                    "grant_type": "authorization_code",
                },
            )
            if token_resp.status_code != 200:
                raise _exchange_failed(f"Google token endpoint returned {token_resp.status_code}")
            access = token_resp.json().get("access_token")
            if not access:
                raise _exchange_failed("Google token response missing access_token")

            user_resp = await client.get(
                GOOGLE_USERINFO_URL,
                headers={"Authorization": f"Bearer {access}"},
            )
            if user_resp.status_code != 200:
                raise _exchange_failed(f"Google userinfo returned {user_resp.status_code}")
            data = user_resp.json()
    except HTTPException:
        raise
    except Exception as e:
        raise _exchange_failed(f"Google OAuth call failed: {e}")

    email = data.get("email")
    if not email:
        raise _exchange_failed("Google userinfo missing email")
    return OAuthUserInfo(
        provider="google",
        oauth_id=data["sub"],
        email=email,
        username=data.get("name") or email.split("@")[0],
        avatar_url=data.get("picture"),
    )


async def exchange_github_code(code: str) -> OAuthUserInfo:
    s = get_settings()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            token_resp = await client.post(
                GITHUB_TOKEN_URL,
                headers={"Accept": "application/json"},
                data={
                    "code": code,
                    "client_id": s.GITHUB_CLIENT_ID,
                    "client_secret": s.GITHUB_CLIENT_SECRET,
                    "redirect_uri": s.GITHUB_REDIRECT_URI,
                },
            )
            if token_resp.status_code != 200:
                raise _exchange_failed(f"GitHub token endpoint returned {token_resp.status_code}")
            access = token_resp.json().get("access_token")
            if not access:
                raise _exchange_failed("GitHub token response missing access_token")

            headers = {"Authorization": f"Bearer {access}", "Accept": "application/vnd.github+json"}
            user_resp = await client.get(GITHUB_USER_URL, headers=headers)
            if user_resp.status_code != 200:
                raise _exchange_failed(f"GitHub user endpoint returned {user_resp.status_code}")
            user = user_resp.json()

            emails_resp = await client.get(GITHUB_EMAILS_URL, headers=headers)
            if emails_resp.status_code != 200:
                raise _exchange_failed(f"GitHub emails endpoint returned {emails_resp.status_code}")
            emails = emails_resp.json()
    except HTTPException:
        raise
    except Exception as e:
        raise _exchange_failed(f"GitHub OAuth call failed: {e}")

    primary = next((e for e in emails if e.get("primary") and e.get("verified")), None)
    if not primary:
        raise _exchange_failed("No verified primary email on GitHub account")

    return OAuthUserInfo(
        provider="github",
        oauth_id=str(user["id"]),
        email=primary["email"],
        username=user["login"],
        avatar_url=user.get("avatar_url"),
    )
```

- [ ] **Step 4: Run tests to confirm they pass**

```powershell
pytest tests/test_oauth.py -v
```

Expected: `5 passed`.

- [ ] **Step 5: Commit**

```bash
git add backend/app/utils/oauth.py backend/tests/test_oauth.py
git commit -m "feat(auth): Google + GitHub OAuth code exchange (TDD with respx)"
```

---

## Task 11: OAuth Routes — login + callback

**Files:**
- Modify: `backend/app/api/routes/auth.py`
- Modify: `backend/tests/test_auth_routes.py`

- [ ] **Step 1: Append failing tests to `backend/tests/test_auth_routes.py`**

```python
import respx
import httpx


def test_google_login_returns_503_when_unconfigured(client, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "")
    # Bust the lru_cache on get_settings
    from app.config import get_settings
    get_settings.cache_clear()
    r = client.get("/api/auth/google/login", follow_redirects=False)
    assert r.status_code == 503
    assert r.json()["detail"]["code"] == "OAUTH_NOT_CONFIGURED"
    get_settings.cache_clear()


def test_google_login_redirects_to_provider_when_configured(client, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "fake-cid")
    monkeypatch.setenv("GOOGLE_REDIRECT_URI", "http://localhost/cb")
    from app.config import get_settings
    get_settings.cache_clear()
    r = client.get("/api/auth/google/login", follow_redirects=False)
    assert r.status_code == 307 or r.status_code == 302
    assert "accounts.google.com" in r.headers["location"]
    assert "state=" in r.headers["location"]
    assert "oauth_state" in r.cookies or "oauth_state" in r.headers.get("set-cookie", "")
    get_settings.cache_clear()


@respx.mock
def test_google_callback_creates_user_and_returns_token_pair(client, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "fake-cid")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "fake-csecret")
    monkeypatch.setenv("GOOGLE_REDIRECT_URI", "http://localhost/cb")
    from app.config import get_settings
    get_settings.cache_clear()

    respx.post("https://oauth2.googleapis.com/token").mock(
        return_value=httpx.Response(200, json={"access_token": "ya29.fake"})
    )
    respx.get("https://openidconnect.googleapis.com/v1/userinfo").mock(
        return_value=httpx.Response(200, json={
            "sub": "g-1", "email": "oauth@example.com",
            "name": "Test User", "picture": None,
        })
    )

    r = client.get(
        "/api/auth/google/callback",
        params={"code": "fake-code", "state": "test-state"},
        cookies={"oauth_state": "test-state"},
    )
    assert r.status_code == 200
    body = r.json()
    assert "access_token" in body
    assert body["user"]["email"] == "oauth@example.com"
    get_settings.cache_clear()


def test_oauth_callback_state_mismatch_returns_400(client, monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "fake-cid")
    from app.config import get_settings
    get_settings.cache_clear()
    r = client.get(
        "/api/auth/google/callback",
        params={"code": "x", "state": "wrong"},
        cookies={"oauth_state": "right"},
    )
    assert r.status_code == 400
    assert r.json()["detail"]["code"] == "OAUTH_STATE_MISMATCH"
    get_settings.cache_clear()
```

- [ ] **Step 2: Run tests to confirm they fail**

```powershell
pytest tests/test_auth_routes.py -v -k "google or oauth"
```

Expected: 4 failures (404 — routes not yet implemented).

- [ ] **Step 3: Append OAuth routes to `backend/app/api/routes/auth.py`**

Add to the imports at the top of the file:

```python
import secrets
from fastapi import HTTPException, Cookie
from fastapi.responses import RedirectResponse
from app.config import get_settings
from app.utils import oauth as oauth_utils
```

Append at the bottom of the file:

```python
def _check_oauth_configured(provider: str):
    s = get_settings()
    cid = s.GOOGLE_CLIENT_ID if provider == "google" else s.GITHUB_CLIENT_ID
    if not cid:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"detail": f"{provider.title()} OAuth is not configured", "code": "OAUTH_NOT_CONFIGURED"},
        )


@router.get("/google/login")
async def google_login():
    _check_oauth_configured("google")
    state = secrets.token_hex(16)
    url = oauth_utils.build_google_authorize_url(state)
    response = RedirectResponse(url, status_code=status.HTTP_302_FOUND)
    response.set_cookie("oauth_state", state, max_age=300, httponly=True, samesite="lax")
    return response


@router.get("/github/login")
async def github_login():
    _check_oauth_configured("github")
    state = secrets.token_hex(16)
    url = oauth_utils.build_github_authorize_url(state)
    response = RedirectResponse(url, status_code=status.HTTP_302_FOUND)
    response.set_cookie("oauth_state", state, max_age=300, httponly=True, samesite="lax")
    return response


def _verify_state(state: str, oauth_state_cookie: str | None):
    if not oauth_state_cookie or oauth_state_cookie != state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"detail": "OAuth state mismatch", "code": "OAUTH_STATE_MISMATCH"},
        )


@router.get("/google/callback", response_model=TokenPair)
async def google_callback(
    code: str,
    state: str,
    oauth_state: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
):
    _verify_state(state, oauth_state)
    info = await oauth_utils.exchange_google_code(code)
    user = auth_service.get_or_create_oauth_user(db, info)
    return auth_service.create_token_pair(user)


@router.get("/github/callback", response_model=TokenPair)
async def github_callback(
    code: str,
    state: str,
    oauth_state: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
):
    _verify_state(state, oauth_state)
    info = await oauth_utils.exchange_github_code(code)
    user = auth_service.get_or_create_oauth_user(db, info)
    return auth_service.create_token_pair(user)
```

- [ ] **Step 4: Run tests to confirm they pass**

```powershell
pytest tests/test_auth_routes.py -v
```

Expected: all auth route tests pass (15 in total: 11 from Tasks 8/9 + 4 OAuth).

- [ ] **Step 5: Commit**

```bash
git add backend/app/api/routes/auth.py backend/tests/test_auth_routes.py
git commit -m "feat(auth): Google + GitHub OAuth routes (login redirect + callback)"
```

---

## Task 12: End-to-End Verification + Smoke Test

- [ ] **Step 1: Run the full test suite**

```powershell
cd backend
pytest tests/ -v
```

Expected: ~28 passed (7 security + 18 auth_service + 11 auth_routes + 5 oauth = 41; some overlap from shared fixtures, expect 38–41 passed). At minimum: zero failures, zero errors.

- [ ] **Step 2: Boot the server**

```powershell
uvicorn app.main:app --reload
```

Expected: starts cleanly, prints `Application startup complete.`

- [ ] **Step 3: Manual smoke test — register → login → me**

In a second terminal (PowerShell):

```powershell
$body = @{username='yash'; email='yash@example.com'; password='test1234'} | ConvertTo-Json
$reg = Invoke-RestMethod -Uri http://localhost:8000/api/auth/register -Method POST -ContentType 'application/json' -Body $body
$reg.user.is_admin   # → True
$reg.access_token    # JWT string

$login_body = @{email='yash@example.com'; password='test1234'} | ConvertTo-Json
$login = Invoke-RestMethod -Uri http://localhost:8000/api/auth/login -Method POST -ContentType 'application/json' -Body $login_body
$login.access_token  # JWT string

$me = Invoke-RestMethod -Uri http://localhost:8000/api/auth/me -Headers @{Authorization="Bearer $($login.access_token)"}
$me.email            # → yash@example.com
```

Expected: all three calls return as commented.

- [ ] **Step 4: Verify OAuth login returns 503 (since real client IDs not set)**

```powershell
try {
  Invoke-RestMethod -Uri http://localhost:8000/api/auth/google/login -MaximumRedirection 0
} catch {
  $_.ErrorDetails.Message
}
```

Expected: 503 response containing `"code":"OAUTH_NOT_CONFIGURED"`.

- [ ] **Step 5: Stop the server (Ctrl+C in the uvicorn terminal)**

- [ ] **Step 6: Final commit (catches anything stray)**

```bash
git status
# If clean, skip. If anything stray, stage and commit:
git add -A
git commit -m "chore: Phase 2 complete — auth + OAuth + rate limiting"
```

---

## Self-Review Checklist

- [x] **Spec coverage:** register/login/refresh/logout/me ✓ (Task 8), Google + GitHub OAuth ✓ (Tasks 10, 11), rate limiter ✓ (Tasks 7, 9), TokenPair/LoginRequest/RefreshRequest/OAuthUserInfo schemas ✓ (Task 2), conftest fixtures ✓ (Task 1), TDD on every service function ✓ (Tasks 3–6), OAuth account linking + first-user-admin ✓ (Task 6), state cookie + verification ✓ (Task 11), error codes (`EMAIL_TAKEN`, `USERNAME_TAKEN`, `INVALID_CREDENTIALS`, `USE_OAUTH_LOGIN`, `INVALID_TOKEN_TYPE`, `USER_NOT_FOUND`, `OAUTH_NOT_CONFIGURED`, `OAUTH_STATE_MISMATCH`, `OAUTH_EXCHANGE_FAILED`) ✓ (across all tasks).

- [x] **No placeholders:** every step has full code blocks or exact commands. No `# TODO`, no `# similar to above`.

- [x] **Type consistency:**
  - `register_user(db, data: UserCreate) -> User` — Task 3 → called from `auth.py` Task 8 ✓
  - `authenticate_user(db, email, password) -> User` — Task 4 → called from Task 8 ✓
  - `create_token_pair(user) -> TokenPair` — Task 5 → called everywhere consistently ✓
  - `refresh_token_pair(db, refresh_token) -> TokenPair` — Task 5 → called from Task 8 ✓
  - `get_or_create_oauth_user(db, info: OAuthUserInfo) -> User` — Task 6 → called from Task 11 ✓
  - `OAuthUserInfo` shape consistent across schemas, service, oauth utilities ✓
  - `TokenPair.user: UserResponse` — Task 2 schema → matches `UserResponse.model_validate(user)` in Task 5 ✓
  - `Limiter` instance imported from `app.middleware.rate_limiter` consistently in Tasks 7, 8 ✓

- [x] **Test counts add up:** 18 auth_service + ~11 auth_routes + ~4 OAuth + 5 OAuth utils + 7 Phase 1 security ≈ 45 tests by end.
