# iYash Project Initialization — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bootstrap the iYash personal app store from zero — full directory scaffold for all 9 phases, fully implemented and runnable Phase 1 backend foundation.

**Architecture:** FastAPI backend with layered architecture (routes → services → models), SQLAlchemy 2.0 ORM with SQLite, Alembic migrations. Frontend and CLI are scaffolded as typed stubs with correct file structure but no logic. All Phase 1 code is production-quality; stubs have module docstrings noting which phase completes them.

**Tech Stack:** Python 3.11+, FastAPI 0.115, SQLAlchemy 2.0, Alembic 1.13, pydantic-settings 2.5, python-jose[cryptography], passlib[bcrypt], python-multipart, React 18, Vite 5, TailwindCSS 3, React Router 6, Axios, Click 8, Rich, httpx

---

## File Map

```
backend/
├── requirements.txt
├── .env.example
├── seed.py                          # stub — Phase 3
├── Dockerfile                       # stub — Phase 8
├── app/
│   ├── __init__.py
│   ├── main.py                      # IMPLEMENT — FastAPI app, CORS, routers, health
│   ├── config.py                    # IMPLEMENT — pydantic-settings Settings + get_settings()
│   ├── database.py                  # IMPLEMENT — engine, SessionLocal, Base, get_db
│   ├── models/
│   │   ├── __init__.py              # IMPLEMENT — re-export all 7 models
│   │   ├── user.py                  # IMPLEMENT
│   │   ├── category.py              # IMPLEMENT
│   │   ├── app.py                   # IMPLEMENT
│   │   ├── app_version.py           # IMPLEMENT
│   │   ├── screenshot.py            # IMPLEMENT
│   │   ├── review.py                # IMPLEMENT
│   │   └── download.py              # IMPLEMENT
│   ├── schemas/
│   │   ├── __init__.py              # IMPLEMENT — re-export all schemas
│   │   ├── user.py                  # IMPLEMENT
│   │   ├── category.py              # IMPLEMENT
│   │   ├── app.py                   # IMPLEMENT
│   │   ├── app_version.py           # IMPLEMENT
│   │   ├── review.py                # IMPLEMENT
│   │   └── download.py              # IMPLEMENT
│   ├── api/
│   │   ├── __init__.py
│   │   ├── deps.py                  # IMPLEMENT — get_db, get_current_user, require_admin
│   │   └── routes/
│   │       ├── __init__.py
│   │       ├── auth.py              # stub — Phase 2
│   │       ├── apps.py              # stub — Phase 3
│   │       ├── admin.py             # stub — Phase 3
│   │       ├── versions.py          # stub — Phase 3
│   │       ├── screenshots.py       # stub — Phase 3
│   │       ├── reviews.py           # stub — Phase 3
│   │       └── downloads.py         # stub — Phase 3
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py          # stub — Phase 2
│   │   ├── app_service.py           # stub — Phase 3
│   │   ├── file_service.py          # stub — Phase 3
│   │   └── stats_service.py         # stub — Phase 3
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── security.py              # IMPLEMENT — bcrypt + JWT
│   │   └── oauth.py                 # stub — Phase 2
│   └── middleware/
│       ├── __init__.py
│       └── rate_limiter.py          # stub — Phase 2
├── alembic/                         # IMPLEMENT — init + env.py + initial migration
├── uploads/
│   ├── icons/.gitkeep
│   ├── screenshots/.gitkeep
│   ├── releases/.gitkeep
│   └── avatars/.gitkeep
└── tests/
    ├── __init__.py
    └── test_security.py             # IMPLEMENT — TDD for security utils

frontend/
├── package.json
├── vite.config.js
├── tailwind.config.js
├── index.html
├── Dockerfile                       # stub
└── src/
    ├── main.jsx                     # stub
    ├── App.jsx                      # stub with route structure
    ├── index.css                    # stub with glassmorphism CSS vars
    ├── api/
    │   ├── client.js                # stub
    │   ├── apps.js                  # stub
    │   ├── auth.js                  # stub
    │   ├── reviews.js               # stub
    │   └── admin.js                 # stub
    ├── contexts/
    │   ├── AuthContext.jsx          # stub
    │   └── ThemeContext.jsx         # stub
    ├── hooks/
    │   ├── useApps.js               # stub
    │   └── useAuth.js               # stub
    ├── utils/
    │   ├── formatters.js            # stub
    │   └── constants.js             # stub
    ├── components/
    │   ├── ui/
    │   │   ├── Button.jsx           # stub
    │   │   ├── Input.jsx            # stub
    │   │   ├── Modal.jsx            # stub
    │   │   ├── Skeleton.jsx         # stub
    │   │   ├── Badge.jsx            # stub
    │   │   ├── Toast.jsx            # stub
    │   │   └── SearchBar.jsx        # stub
    │   ├── layout/
    │   │   ├── Navbar.jsx           # stub
    │   │   ├── Footer.jsx           # stub
    │   │   └── MobileNav.jsx        # stub
    │   ├── apps/
    │   │   └── AppCard.jsx          # stub
    │   ├── reviews/
    │   │   └── ReviewCard.jsx       # stub
    │   ├── auth/
    │   │   ├── LoginForm.jsx        # stub
    │   │   └── RegisterForm.jsx     # stub
    │   └── admin/
    │       └── AppUploadForm.jsx    # stub
    └── pages/
        ├── Home.jsx                 # stub
        ├── Browse.jsx               # stub
        ├── AppDetail.jsx            # stub
        ├── Login.jsx                # stub
        ├── Register.jsx             # stub
        ├── Profile.jsx              # stub
        ├── NotFound.jsx             # stub
        └── admin/
            ├── Dashboard.jsx        # stub
            ├── ManageApps.jsx       # stub
            ├── CreateApp.jsx        # stub
            ├── EditApp.jsx          # stub
            └── Analytics.jsx        # stub

cli/
├── pyproject.toml
├── setup.py
└── iyash_cli/
    ├── __init__.py
    ├── main.py
    ├── auth.py
    ├── apps.py
    ├── versions.py
    └── config_cmd.py

docker-compose.yml
nginx.conf
Makefile
.env.example
```

---

## Task 1: Backend Directory Structure

**Files:**
- Create: `backend/app/__init__.py`
- Create: `backend/app/models/__init__.py`
- Create: `backend/app/schemas/__init__.py`
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/api/routes/__init__.py`
- Create: `backend/app/services/__init__.py`
- Create: `backend/app/utils/__init__.py`
- Create: `backend/app/middleware/__init__.py`
- Create: `backend/tests/__init__.py`
- Create: `backend/uploads/{icons,screenshots,releases,avatars}/.gitkeep`

- [ ] **Step 1: Create all directories and empty `__init__.py` files**

Run in PowerShell from project root:
```powershell
$dirs = @(
  "backend/app", "backend/app/models", "backend/app/schemas",
  "backend/app/api", "backend/app/api/routes", "backend/app/services",
  "backend/app/utils", "backend/app/middleware", "backend/tests",
  "backend/uploads/icons", "backend/uploads/screenshots",
  "backend/uploads/releases", "backend/uploads/avatars"
)
foreach ($d in $dirs) { New-Item -ItemType Directory -Force -Path $d | Out-Null }

$initFiles = @(
  "backend/app/__init__.py", "backend/app/models/__init__.py",
  "backend/app/schemas/__init__.py", "backend/app/api/__init__.py",
  "backend/app/api/routes/__init__.py", "backend/app/services/__init__.py",
  "backend/app/utils/__init__.py", "backend/app/middleware/__init__.py",
  "backend/tests/__init__.py"
)
foreach ($f in $initFiles) { New-Item -ItemType File -Force -Path $f | Out-Null }

foreach ($sub in @("icons","screenshots","releases","avatars")) {
  New-Item -ItemType File -Force -Path "backend/uploads/$sub/.gitkeep" | Out-Null
}
```

- [ ] **Step 2: Write `backend/requirements.txt`**

```
fastapi==0.115.0
uvicorn[standard]==0.30.6
sqlalchemy==2.0.35
alembic==1.13.3
pydantic-settings==2.5.2
pydantic[email]==2.9.2
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.12
httpx==0.27.2
qrcode[pil]==8.0
pillow==10.4.0
slowapi==0.1.9
pytest==8.3.3
pytest-asyncio==0.24.0
httpx==0.27.2
```

- [ ] **Step 3: Commit**

```bash
git init
git add backend/
git commit -m "chore: initialize backend directory structure"
```

---

## Task 2: Environment Config

**Files:**
- Create: `backend/.env.example`
- Create: `backend/app/config.py`

- [ ] **Step 1: Write `backend/.env.example`**

```env
# App
APP_NAME=iYash
APP_URL=http://localhost
SECRET_KEY=generate-a-random-64-char-string-here

# Database
DATABASE_URL=sqlite:///./iyash.db

# JWT
JWT_SECRET=generate-another-random-64-char-string-here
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

# Frontend (used by Vite)
VITE_API_URL=http://localhost/api
VITE_APP_NAME=iYash
```

- [ ] **Step 2: Copy `.env.example` to `.env` (for local dev)**

```powershell
Copy-Item backend/.env.example backend/.env
```

Open `backend/.env` and fill in `SECRET_KEY` and `JWT_SECRET` with any 64-character strings for local dev. Example values:
```
SECRET_KEY=devonlysecretkey1234567890abcdefghijklmnopqrstuvwxyz1234567890ab
JWT_SECRET=devonlyjwtsecret1234567890abcdefghijklmnopqrstuvwxyz1234567890ab
```

- [ ] **Step 3: Write `backend/app/config.py`**

```python
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "iYash"
    APP_URL: str = "http://localhost"
    SECRET_KEY: str = "changeme"

    DATABASE_URL: str = "sqlite:///./iyash.db"

    JWT_SECRET: str = "changeme"
    JWT_ACCESS_EXPIRE_MINUTES: int = 15
    JWT_REFRESH_EXPIRE_DAYS: int = 7

    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost/api/auth/google/callback"

    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""
    GITHUB_REDIRECT_URI: str = "http://localhost/api/auth/github/callback"

    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 500


@lru_cache
def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 4: Verify config loads**

```powershell
cd backend
python -c "from app.config import get_settings; s = get_settings(); print(s.APP_NAME)"
```

Expected output: `iYash`

- [ ] **Step 5: Commit**

```bash
git add backend/.env.example backend/app/config.py
git commit -m "feat: add pydantic-settings config"
```

---

## Task 3: Database Setup

**Files:**
- Create: `backend/app/database.py`

- [ ] **Step 1: Write `backend/app/database.py`**

```python
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.config import get_settings


class Base(DeclarativeBase):
    pass


def _make_engine():
    settings = get_settings()
    connect_args = {"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {}
    return create_engine(settings.DATABASE_URL, connect_args=connect_args)


engine = _make_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 2: Verify import**

```powershell
python -c "from app.database import Base, SessionLocal, get_db; print('OK')"
```

Expected: `OK`

- [ ] **Step 3: Commit**

```bash
git add backend/app/database.py
git commit -m "feat: add SQLAlchemy database setup"
```

---

## Task 4: Models

**Files:**
- Create: `backend/app/models/user.py`
- Create: `backend/app/models/category.py`
- Create: `backend/app/models/app.py`
- Create: `backend/app/models/app_version.py`
- Create: `backend/app/models/screenshot.py`
- Create: `backend/app/models/review.py`
- Create: `backend/app/models/download.py`
- Modify: `backend/app/models/__init__.py`

- [ ] **Step 1: Write `backend/app/models/user.py`**

```python
from datetime import datetime
from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    oauth_provider: Mapped[str | None] = mapped_column(String(20), nullable=True)
    oauth_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    reviews: Mapped[list["Review"]] = relationship("Review", back_populates="user")
```

- [ ] **Step 2: Write `backend/app/models/category.py`**

```python
from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    icon: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)

    apps: Mapped[list["App"]] = relationship("App", back_populates="category")
```

- [ ] **Step 3: Write `backend/app/models/app.py`**

```python
from datetime import datetime
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class App(Base):
    __tablename__ = "apps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    tagline: Mapped[str | None] = mapped_column(String(255), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("categories.id"), nullable=True)
    icon_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False)
    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)
    average_rating: Mapped[float] = mapped_column(Float, default=0.0)
    download_count: Mapped[int] = mapped_column(Integer, default=0)
    install_instructions: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    category: Mapped["Category | None"] = relationship("Category", back_populates="apps")
    creator: Mapped["User"] = relationship("User")
    versions: Mapped[list["AppVersion"]] = relationship("AppVersion", back_populates="app", cascade="all, delete-orphan")
    screenshots: Mapped[list["Screenshot"]] = relationship("Screenshot", back_populates="app", cascade="all, delete-orphan", order_by="Screenshot.sort_order")
    reviews: Mapped[list["Review"]] = relationship("Review", back_populates="app", cascade="all, delete-orphan")
    downloads: Mapped[list["Download"]] = relationship("Download", back_populates="app", cascade="all, delete-orphan")
```

- [ ] **Step 4: Write `backend/app/models/app_version.py`**

```python
from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class AppVersion(Base):
    __tablename__ = "app_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    app_id: Mapped[int] = mapped_column(Integer, ForeignKey("apps.id"), nullable=False)
    version_string: Mapped[str] = mapped_column(String(50), nullable=False)
    changelog: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sha256_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    platform: Mapped[str | None] = mapped_column(String(20), nullable=True)
    download_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    app: Mapped["App"] = relationship("App", back_populates="versions")
```

- [ ] **Step 5: Write `backend/app/models/screenshot.py`**

```python
from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Screenshot(Base):
    __tablename__ = "screenshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    app_id: Mapped[int] = mapped_column(Integer, ForeignKey("apps.id"), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    caption: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)

    app: Mapped["App"] = relationship("App", back_populates="screenshots")
```

- [ ] **Step 6: Write `backend/app/models/review.py`**

```python
from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (UniqueConstraint("app_id", "user_id", name="uq_review_app_user"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    app_id: Mapped[int] = mapped_column(Integer, ForeignKey("apps.id"), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    rating: Mapped[int] = mapped_column(Integer, nullable=False)
    body: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    app: Mapped["App"] = relationship("App", back_populates="reviews")
    user: Mapped["User"] = relationship("User", back_populates="reviews")
```

- [ ] **Step 7: Write `backend/app/models/download.py`**

```python
from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Download(Base):
    __tablename__ = "downloads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    app_id: Mapped[int] = mapped_column(Integer, ForeignKey("apps.id"), nullable=False)
    version_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("app_versions.id"), nullable=True)
    user_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(500), nullable=True)
    downloaded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    app: Mapped["App"] = relationship("App", back_populates="downloads")
    version: Mapped["AppVersion | None"] = relationship("AppVersion")
```

- [ ] **Step 8: Write `backend/app/models/__init__.py`**

```python
from app.models.user import User
from app.models.category import Category
from app.models.app import App
from app.models.app_version import AppVersion
from app.models.screenshot import Screenshot
from app.models.review import Review
from app.models.download import Download

__all__ = ["User", "Category", "App", "AppVersion", "Screenshot", "Review", "Download"]
```

- [ ] **Step 9: Verify all models import cleanly**

```powershell
python -c "from app.models import User, Category, App, AppVersion, Screenshot, Review, Download; print('All models OK')"
```

Expected: `All models OK`

- [ ] **Step 10: Commit**

```bash
git add backend/app/models/
git commit -m "feat: add all 7 SQLAlchemy models"
```

---

## Task 5: Pydantic Schemas

**Files:**
- Create: `backend/app/schemas/user.py`
- Create: `backend/app/schemas/category.py`
- Create: `backend/app/schemas/app.py`
- Create: `backend/app/schemas/app_version.py`
- Create: `backend/app/schemas/review.py`
- Create: `backend/app/schemas/download.py`
- Modify: `backend/app/schemas/__init__.py`

- [ ] **Step 1: Write `backend/app/schemas/user.py`**

```python
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr


class UserBase(BaseModel):
    username: str
    email: EmailStr


class UserCreate(UserBase):
    password: str


class UserUpdate(BaseModel):
    username: Optional[str] = None
    avatar_url: Optional[str] = None


class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_admin: bool
    avatar_url: Optional[str] = None
    oauth_provider: Optional[str] = None
    created_at: datetime
```

- [ ] **Step 2: Write `backend/app/schemas/category.py`**

```python
from typing import Optional
from pydantic import BaseModel, ConfigDict


class CategoryBase(BaseModel):
    name: str
    slug: str
    icon: Optional[str] = None
    description: Optional[str] = None


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    icon: Optional[str] = None
    description: Optional[str] = None


class CategoryResponse(CategoryBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
```

- [ ] **Step 3: Write `backend/app/schemas/app_version.py`**

```python
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class AppVersionBase(BaseModel):
    version_string: str
    changelog: Optional[str] = None
    platform: Optional[str] = None


class AppVersionCreate(AppVersionBase):
    pass


class AppVersionUpdate(BaseModel):
    changelog: Optional[str] = None


class AppVersionResponse(AppVersionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    app_id: int
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    sha256_hash: Optional[str] = None
    download_count: int
    created_at: datetime
```

- [ ] **Step 4: Write `backend/app/schemas/app.py`**

```python
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from app.schemas.category import CategoryResponse
from app.schemas.app_version import AppVersionResponse


class AppBase(BaseModel):
    name: str
    tagline: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[int] = None
    icon_url: Optional[str] = None
    install_instructions: Optional[dict] = None


class AppCreate(AppBase):
    pass


class AppUpdate(BaseModel):
    name: Optional[str] = None
    tagline: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[int] = None
    icon_url: Optional[str] = None
    is_published: Optional[bool] = None
    is_featured: Optional[bool] = None
    install_instructions: Optional[dict] = None


class AppResponse(AppBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    is_published: bool
    is_featured: bool
    average_rating: float
    download_count: int
    created_by: int
    created_at: datetime
    updated_at: datetime
    category: Optional[CategoryResponse] = None
    versions: list[AppVersionResponse] = []
```

- [ ] **Step 5: Write `backend/app/schemas/review.py`**

```python
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field
from app.schemas.user import UserResponse


class ReviewBase(BaseModel):
    rating: int = Field(ge=1, le=5)
    body: Optional[str] = None


class ReviewCreate(ReviewBase):
    pass


class ReviewUpdate(BaseModel):
    rating: Optional[int] = Field(None, ge=1, le=5)
    body: Optional[str] = None


class ReviewResponse(ReviewBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    app_id: int
    user_id: int
    created_at: datetime
    user: Optional[UserResponse] = None
```

- [ ] **Step 6: Write `backend/app/schemas/download.py`**

```python
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class DownloadCreate(BaseModel):
    app_id: int
    version_id: Optional[int] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None


class DownloadResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    app_id: int
    version_id: Optional[int] = None
    user_id: Optional[int] = None
    downloaded_at: datetime
```

- [ ] **Step 7: Write `backend/app/schemas/__init__.py`**

```python
from app.schemas.user import UserCreate, UserUpdate, UserResponse
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryResponse
from app.schemas.app_version import AppVersionCreate, AppVersionUpdate, AppVersionResponse
from app.schemas.app import AppCreate, AppUpdate, AppResponse
from app.schemas.review import ReviewCreate, ReviewUpdate, ReviewResponse
from app.schemas.download import DownloadCreate, DownloadResponse

__all__ = [
    "UserCreate", "UserUpdate", "UserResponse",
    "CategoryCreate", "CategoryUpdate", "CategoryResponse",
    "AppVersionCreate", "AppVersionUpdate", "AppVersionResponse",
    "AppCreate", "AppUpdate", "AppResponse",
    "ReviewCreate", "ReviewUpdate", "ReviewResponse",
    "DownloadCreate", "DownloadResponse",
]
```

- [ ] **Step 8: Verify schemas import**

```powershell
python -c "from app.schemas import AppCreate, AppResponse, UserCreate, UserResponse, ReviewCreate; print('All schemas OK')"
```

Expected: `All schemas OK`

- [ ] **Step 9: Commit**

```bash
git add backend/app/schemas/
git commit -m "feat: add all Pydantic schemas"
```

---

## Task 6: Security Utilities (TDD)

**Files:**
- Create: `backend/app/utils/security.py`
- Create: `backend/tests/test_security.py`

- [ ] **Step 1: Write the failing tests in `backend/tests/test_security.py`**

```python
import pytest
from app.utils.security import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from fastapi import HTTPException


def test_hash_password_returns_bcrypt_hash():
    hashed = hash_password("mysecretpassword")
    assert hashed.startswith("$2b$")
    assert hashed != "mysecretpassword"


def test_verify_password_correct():
    hashed = hash_password("correct")
    assert verify_password("correct", hashed) is True


def test_verify_password_wrong():
    hashed = hash_password("correct")
    assert verify_password("wrong", hashed) is False


def test_create_and_decode_access_token():
    token = create_access_token({"sub": "42"})
    payload = decode_token(token)
    assert payload["sub"] == "42"
    assert payload["type"] == "access"


def test_create_and_decode_refresh_token():
    token = create_refresh_token({"sub": "42"})
    payload = decode_token(token)
    assert payload["sub"] == "42"
    assert payload["type"] == "refresh"


def test_decode_invalid_token_raises_401():
    with pytest.raises(HTTPException) as exc:
        decode_token("not.a.valid.token")
    assert exc.value.status_code == 401


def test_each_hash_is_unique():
    h1 = hash_password("same")
    h2 = hash_password("same")
    assert h1 != h2
```

- [ ] **Step 2: Run tests to confirm they fail (module not found)**

```powershell
cd backend
pytest tests/test_security.py -v
```

Expected: `ERROR` — `ModuleNotFoundError: No module named 'app.utils.security'`

- [ ] **Step 3: Write `backend/app/utils/security.py`**

```python
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import HTTPException, status
from app.config import get_settings

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain: str) -> str:
    return _pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return _pwd_context.verify(plain, hashed)


def create_access_token(data: dict) -> str:
    settings = get_settings()
    payload = data.copy()
    payload.update({
        "exp": datetime.utcnow() + timedelta(minutes=settings.JWT_ACCESS_EXPIRE_MINUTES),
        "type": "access",
    })
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")


def create_refresh_token(data: dict) -> str:
    settings = get_settings()
    payload = data.copy()
    payload.update({
        "exp": datetime.utcnow() + timedelta(days=settings.JWT_REFRESH_EXPIRE_DAYS),
        "type": "refresh",
    })
    return jwt.encode(payload, settings.JWT_SECRET, algorithm="HS256")


def decode_token(token: str) -> dict:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=["HS256"])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"detail": "Invalid or expired token", "code": "INVALID_TOKEN"},
        )
```

- [ ] **Step 4: Run tests to confirm they all pass**

```powershell
pytest tests/test_security.py -v
```

Expected output:
```
tests/test_security.py::test_hash_password_returns_bcrypt_hash PASSED
tests/test_security.py::test_verify_password_correct PASSED
tests/test_security.py::test_verify_password_wrong PASSED
tests/test_security.py::test_create_and_decode_access_token PASSED
tests/test_security.py::test_create_and_decode_refresh_token PASSED
tests/test_security.py::test_decode_invalid_token_raises_401 PASSED
tests/test_security.py::test_each_hash_is_unique PASSED
7 passed
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/utils/security.py backend/tests/test_security.py
git commit -m "feat: add JWT + bcrypt security utils (TDD)"
```

---

## Task 7: Dependency Injection

**Files:**
- Create: `backend/app/api/deps.py`

- [ ] **Step 1: Write `backend/app/api/deps.py`**

```python
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.utils.security import decode_token

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"detail": "Authentication required", "code": "NOT_AUTHENTICATED"},
        )
    payload = decode_token(credentials.credentials)
    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"detail": "Invalid token payload", "code": "INVALID_TOKEN"},
        )
    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"detail": "User not found", "code": "USER_NOT_FOUND"},
        )
    return user


def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
    db: Session = Depends(get_db),
) -> Optional[User]:
    if not credentials:
        return None
    try:
        payload = decode_token(credentials.credentials)
        user_id = payload.get("sub")
        if user_id is None:
            return None
        return db.query(User).filter(User.id == int(user_id)).first()
    except HTTPException:
        return None


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"detail": "Admin access required", "code": "FORBIDDEN"},
        )
    return current_user
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/api/deps.py
git commit -m "feat: add dependency injection (get_db, auth, require_admin)"
```

---

## Task 8: Stub Routes + main.py

**Files:**
- Create: `backend/app/api/routes/auth.py`
- Create: `backend/app/api/routes/apps.py`
- Create: `backend/app/api/routes/admin.py`
- Create: `backend/app/api/routes/versions.py`
- Create: `backend/app/api/routes/screenshots.py`
- Create: `backend/app/api/routes/reviews.py`
- Create: `backend/app/api/routes/downloads.py`
- Create: `backend/app/main.py`

- [ ] **Step 1: Write all stub route files**

`backend/app/api/routes/auth.py`:
```python
"""Auth routes — Phase 2: register, login, refresh, logout, me, OAuth."""
from fastapi import APIRouter

router = APIRouter()
```

`backend/app/api/routes/apps.py`:
```python
"""Public app routes — Phase 3: list, detail, search, categories."""
from fastapi import APIRouter

router = APIRouter()
```

`backend/app/api/routes/admin.py`:
```python
"""Admin routes — Phase 3: app CRUD, file uploads, featured/published toggles."""
from fastapi import APIRouter

router = APIRouter()
```

`backend/app/api/routes/versions.py`:
```python
"""Version management routes — Phase 3."""
from fastapi import APIRouter

router = APIRouter()
```

`backend/app/api/routes/screenshots.py`:
```python
"""Screenshot management routes — Phase 3."""
from fastapi import APIRouter

router = APIRouter()
```

`backend/app/api/routes/reviews.py`:
```python
"""Review routes — Phase 3."""
from fastapi import APIRouter

router = APIRouter()
```

`backend/app/api/routes/downloads.py`:
```python
"""Download + logging routes — Phase 3."""
from fastapi import APIRouter

router = APIRouter()
```

- [ ] **Step 2: Write `backend/app/main.py`**

```python
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import get_settings
from app.api.routes import auth, apps, admin, versions, screenshots, reviews, downloads

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    description="Personal app store API",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        settings.APP_URL,
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(apps.router, prefix="/api/apps", tags=["apps"])
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])
app.include_router(versions.router, prefix="/api/versions", tags=["versions"])
app.include_router(screenshots.router, prefix="/api/screenshots", tags=["screenshots"])
app.include_router(reviews.router, prefix="/api/reviews", tags=["reviews"])
app.include_router(downloads.router, prefix="/api/downloads", tags=["downloads"])


@app.get("/api/health", tags=["health"])
async def health_check():
    return {"status": "ok", "app": settings.APP_NAME}
```

- [ ] **Step 3: Verify app imports without errors**

```powershell
python -c "from app.main import app; print('main.py OK')"
```

Expected: `main.py OK`

- [ ] **Step 4: Commit**

```bash
git add backend/app/api/routes/ backend/app/main.py
git commit -m "feat: add FastAPI app entry point and stub routers"
```

---

## Task 9: Alembic Setup + Initial Migration

- [ ] **Step 1: Install dependencies**

```powershell
cd backend
pip install -r requirements.txt
```

- [ ] **Step 2: Initialize Alembic**

```powershell
alembic init alembic
```

This creates `backend/alembic/` with `env.py`, `script.py.mako`, and `versions/`.

- [ ] **Step 3: Replace `backend/alembic/env.py` with this content**

```python
import sys
import os
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import get_settings
from app.database import Base
from app.models import User, Category, App, AppVersion, Screenshot, Review, Download  # noqa: F401

config = context.config
settings = get_settings()
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

- [ ] **Step 4: Generate initial migration**

```powershell
alembic revision --autogenerate -m "initial schema"
```

Expected: `Generating .../alembic/versions/xxxx_initial_schema.py ... done`

- [ ] **Step 5: Apply migration**

```powershell
alembic upgrade head
```

Expected output ends with: `Running upgrade -> xxxx, initial schema`

- [ ] **Step 6: Verify 7 tables were created**

```powershell
python -c "
import sqlite3
conn = sqlite3.connect('iyash.db')
tables = [r[0] for r in conn.execute(\"SELECT name FROM sqlite_master WHERE type='table'\").fetchall()]
print(sorted(tables))
conn.close()
"
```

Expected: `['app_versions', 'apps', 'categories', 'downloads', 'reviews', 'screenshots', 'users']`

- [ ] **Step 7: Commit**

```bash
git add backend/alembic/ backend/alembic.ini
git commit -m "feat: add Alembic migrations — initial schema (7 tables)"
```

---

## Task 10: Stub Services, Utils, and Middleware

**Files:** All stubs only — no logic.

- [ ] **Step 1: Write service stubs**

`backend/app/services/auth_service.py`:
```python
"""Auth service — Phase 2: register, login, refresh tokens, OAuth account linking."""
```

`backend/app/services/app_service.py`:
```python
"""App service — Phase 3: CRUD, search, slug generation, rating recalculation."""
```

`backend/app/services/file_service.py`:
```python
"""File service — Phase 3: upload validation, storage, SHA-256 hashing."""
```

`backend/app/services/stats_service.py`:
```python
"""Stats service — Phase 3: download counts, top apps, category breakdowns."""
```

- [ ] **Step 2: Write util and middleware stubs**

`backend/app/utils/oauth.py`:
```python
"""OAuth utilities — Phase 2: Google and GitHub OAuth flow helpers."""
```

`backend/app/middleware/rate_limiter.py`:
```python
"""Rate limiter middleware — Phase 2: slowapi integration."""
```

- [ ] **Step 3: Write `backend/seed.py` stub**

```python
"""
Database seeding script — Phase 3.
Run after alembic upgrade head to populate sample data.
Usage: python seed.py
"""
```

- [ ] **Step 4: Commit**

```bash
git add backend/app/services/ backend/app/utils/oauth.py backend/app/middleware/ backend/seed.py
git commit -m "chore: add stub services, oauth utils, middleware, and seed script"
```

---

## Task 11: Frontend Scaffold

- [ ] **Step 1: Create frontend directory structure**

```powershell
$frontendDirs = @(
  "frontend/src/api", "frontend/src/contexts", "frontend/src/hooks",
  "frontend/src/utils", "frontend/src/components/ui", "frontend/src/components/layout",
  "frontend/src/components/apps", "frontend/src/components/reviews",
  "frontend/src/components/auth", "frontend/src/components/admin",
  "frontend/src/pages/admin", "frontend/public"
)
foreach ($d in $frontendDirs) { New-Item -ItemType Directory -Force -Path $d | Out-Null }
```

- [ ] **Step 2: Write `frontend/package.json`**

```json
{
  "name": "iyash-frontend",
  "private": true,
  "version": "0.0.1",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview",
    "lint": "eslint . --ext js,jsx --report-unused-disable-directives --max-warnings 0"
  },
  "dependencies": {
    "axios": "^1.7.7",
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "react-router-dom": "^6.27.0"
  },
  "devDependencies": {
    "@types/react": "^18.3.11",
    "@types/react-dom": "^18.3.1",
    "@vitejs/plugin-react": "^4.3.2",
    "autoprefixer": "^10.4.20",
    "eslint": "^9.13.0",
    "postcss": "^8.4.47",
    "tailwindcss": "^3.4.14",
    "vite": "^5.4.10"
  }
}
```

- [ ] **Step 3: Write `frontend/vite.config.js`**

```js
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://localhost:8000',
      '/uploads': 'http://localhost:8000',
    },
  },
})
```

- [ ] **Step 4: Write `frontend/tailwind.config.js`**

```js
/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,jsx}'],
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
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
```

- [ ] **Step 5: Write `frontend/postcss.config.js`**

```js
export default {
  plugins: {
    tailwindcss: {},
    autoprefixer: {},
  },
}
```

- [ ] **Step 6: Write `frontend/index.html`**

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <link rel="icon" type="image/svg+xml" href="/vite.svg" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet" />
    <script>
      // Prevent dark mode flash — read theme before React hydrates
      const theme = localStorage.getItem('theme') || 'light';
      if (theme === 'dark') document.documentElement.classList.add('dark');
    </script>
    <title>iYash</title>
  </head>
  <body class="bg-brand-light dark:bg-surface-dark font-sans">
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
```

- [ ] **Step 7: Write `frontend/src/index.css`**

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

@layer components {
  .glass {
    @apply bg-brand-light/15 backdrop-blur-xl border border-brand-light/25 rounded-2xl;
    box-shadow: 0 8px 32px rgba(90, 43, 41, 0.1);
  }

  .dark .glass {
    @apply bg-brand-dark/25 border-brand-secondary/15;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
  }

  .btn {
    @apply transition-all duration-200 ease-in-out;
  }

  .btn:hover {
    @apply scale-[1.02];
  }

  .btn:active {
    @apply scale-[0.98];
  }

  .card {
    @apply transition-all duration-300 ease-in-out;
  }

  .card:hover {
    @apply -translate-y-1;
  }

  .page-enter {
    animation: fadeIn 300ms ease;
  }
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: translateY(0); }
}
```

- [ ] **Step 8: Write `frontend/src/main.jsx`**

```jsx
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
```

- [ ] **Step 9: Write `frontend/src/App.jsx`**

```jsx
import { BrowserRouter, Routes, Route } from 'react-router-dom'
// Pages — implemented in Phase 5 & 6
// import Home from './pages/Home.jsx'

/**
 * Root router. All routes are defined here.
 * Phases 5 & 6 fill in the actual page components.
 */
export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<div className="p-8 text-brand-dark">iYash — coming soon</div>} />
      </Routes>
    </BrowserRouter>
  )
}
```

- [ ] **Step 10: Write placeholder stub files for all components and pages**

Create these files — each is a minimal exported component stub:

`frontend/src/api/client.js`:
```js
/** Axios instance with auth interceptors — Phase 4 */
import axios from 'axios'
const client = axios.create({ baseURL: import.meta.env.VITE_API_URL || '/api' })
export default client
```

`frontend/src/api/apps.js`:
```js
/** App API calls — Phase 4 */
```

`frontend/src/api/auth.js`:
```js
/** Auth API calls — Phase 4 */
```

`frontend/src/api/reviews.js`:
```js
/** Review API calls — Phase 4 */
```

`frontend/src/api/admin.js`:
```js
/** Admin API calls — Phase 4 */
```

`frontend/src/contexts/AuthContext.jsx`:
```jsx
/** Auth context — Phase 4 */
import { createContext, useContext } from 'react'
export const AuthContext = createContext(null)
export const useAuth = () => useContext(AuthContext)
export function AuthProvider({ children }) { return children }
```

`frontend/src/contexts/ThemeContext.jsx`:
```jsx
/** Theme context — Phase 4 */
import { createContext, useContext } from 'react'
export const ThemeContext = createContext(null)
export const useTheme = () => useContext(ThemeContext)
export function ThemeProvider({ children }) { return children }
```

For each of these files below, write the same minimal stub:
```jsx
/** [ComponentName] — Phase [N] */
export default function [ComponentName]() { return null }
```

Files to create (substitute component name):
- `frontend/src/components/ui/Button.jsx` — Phase 4
- `frontend/src/components/ui/Input.jsx` — Phase 4
- `frontend/src/components/ui/Modal.jsx` — Phase 4
- `frontend/src/components/ui/Skeleton.jsx` — Phase 4
- `frontend/src/components/ui/Badge.jsx` — Phase 4
- `frontend/src/components/ui/Toast.jsx` — Phase 4
- `frontend/src/components/ui/SearchBar.jsx` — Phase 4
- `frontend/src/components/layout/Navbar.jsx` — Phase 5
- `frontend/src/components/layout/Footer.jsx` — Phase 5
- `frontend/src/components/layout/MobileNav.jsx` — Phase 5
- `frontend/src/components/apps/AppCard.jsx` — Phase 5
- `frontend/src/components/reviews/ReviewCard.jsx` — Phase 5
- `frontend/src/components/auth/LoginForm.jsx` — Phase 5
- `frontend/src/components/auth/RegisterForm.jsx` — Phase 5
- `frontend/src/components/admin/AppUploadForm.jsx` — Phase 6
- `frontend/src/pages/Home.jsx` — Phase 5
- `frontend/src/pages/Browse.jsx` — Phase 5
- `frontend/src/pages/AppDetail.jsx` — Phase 5
- `frontend/src/pages/Login.jsx` — Phase 5
- `frontend/src/pages/Register.jsx` — Phase 5
- `frontend/src/pages/Profile.jsx` — Phase 5
- `frontend/src/pages/NotFound.jsx` — Phase 5
- `frontend/src/pages/admin/Dashboard.jsx` — Phase 6
- `frontend/src/pages/admin/ManageApps.jsx` — Phase 6
- `frontend/src/pages/admin/CreateApp.jsx` — Phase 6
- `frontend/src/pages/admin/EditApp.jsx` — Phase 6
- `frontend/src/pages/admin/Analytics.jsx` — Phase 6

`frontend/src/hooks/useApps.js`:
```js
/** useApps hook — Phase 4 */
```

`frontend/src/hooks/useAuth.js`:
```js
/** useAuth hook — Phase 4 */
```

`frontend/src/utils/formatters.js`:
```js
/** Formatters (dates, file sizes, ratings) — Phase 4 */
```

`frontend/src/utils/constants.js`:
```js
/** App-wide constants — Phase 4 */
export const PLATFORMS = ['windows', 'mac', 'linux', 'android', 'ios', 'web']
export const RATING_MAX = 5
```

- [ ] **Step 11: Write `frontend/Dockerfile` stub**

```dockerfile
# Frontend Dockerfile — Phase 8
# Multi-stage: build with Node, serve with nginx
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
EXPOSE 80
```

- [ ] **Step 12: Commit**

```bash
git add frontend/
git commit -m "chore: scaffold full frontend structure (stubs — Phases 4-6)"
```

---

## Task 12: CLI Scaffold

- [ ] **Step 1: Create CLI directory structure**

```powershell
New-Item -ItemType Directory -Force -Path "cli/iyash_cli" | Out-Null
```

- [ ] **Step 2: Write `cli/pyproject.toml`**

```toml
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.backends.legacy:build"

[project]
name = "iyash-cli"
version = "0.1.0"
description = "CLI tool for the iYash personal app store"
requires-python = ">=3.11"
dependencies = [
    "click>=8.1.7",
    "rich>=13.9.0",
    "httpx>=0.27.2",
]

[project.scripts]
iyash = "iyash_cli.main:cli"
```

- [ ] **Step 3: Write `cli/setup.py`**

```python
from setuptools import setup
setup()
```

- [ ] **Step 4: Write CLI stub files**

`cli/iyash_cli/__init__.py`:
```python
"""iyash-cli — command-line interface for the iYash app store."""
```

`cli/iyash_cli/main.py`:
```python
"""Entry point — Phase 7."""
import click
from iyash_cli import auth, apps, versions, config_cmd

@click.group()
def cli():
    """iYash personal app store CLI."""

cli.add_command(auth.auth)
cli.add_command(apps.apps)
cli.add_command(versions.versions)
cli.add_command(config_cmd.config)
```

`cli/iyash_cli/auth.py`:
```python
"""Auth commands (login, logout, whoami) — Phase 7."""
import click

@click.group()
def auth():
    """Authentication commands."""
```

`cli/iyash_cli/apps.py`:
```python
"""App commands (list, info, download) — Phase 7."""
import click

@click.group()
def apps():
    """App management commands."""
```

`cli/iyash_cli/versions.py`:
```python
"""Version commands (publish, list) — Phase 7."""
import click

@click.group()
def versions():
    """Version management commands."""
```

`cli/iyash_cli/config_cmd.py`:
```python
"""Config commands (set server URL, show config) — Phase 7."""
import click

@click.group(name="config")
def config():
    """CLI configuration commands."""
```

- [ ] **Step 5: Commit**

```bash
git add cli/
git commit -m "chore: scaffold CLI structure (stubs — Phase 7)"
```

---

## Task 13: DevOps Stubs

- [ ] **Step 1: Write `backend/Dockerfile`**

```dockerfile
# Backend Dockerfile — Phase 8
# Multi-stage: build and run FastAPI with uvicorn
FROM python:3.11-slim AS base
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 2: Write `docker-compose.yml`**

```yaml
# docker-compose.yml — Phase 8 (stub)
version: "3.9"

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    volumes:
      - ./backend/uploads:/app/uploads
      - ./backend/iyash.db:/app/iyash.db
    env_file:
      - ./backend/.env

  frontend:
    build: ./frontend
    ports:
      - "5173:80"
    depends_on:
      - backend

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf
    depends_on:
      - backend
      - frontend
```

- [ ] **Step 3: Write `nginx.conf`**

```nginx
# nginx.conf — Phase 8 (stub)
server {
    listen 80;
    client_max_body_size 500M;

    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /uploads/ {
        proxy_pass http://backend:8000;
    }

    location / {
        proxy_pass http://frontend:80;
        proxy_set_header Host $host;
    }
}
```

- [ ] **Step 4: Write `Makefile`**

```makefile
.PHONY: dev backend frontend install migrate seed test

dev:
	@echo "Start backend: cd backend && uvicorn app.main:app --reload"
	@echo "Start frontend: cd frontend && npm run dev"

install:
	cd backend && pip install -r requirements.txt
	cd frontend && npm install
	cd cli && pip install -e .

migrate:
	cd backend && alembic upgrade head

seed:
	cd backend && python seed.py

test:
	cd backend && pytest tests/ -v

docker-up:
	docker compose up --build

docker-down:
	docker compose down
```

- [ ] **Step 5: Write root `.env.example`**

```env
# Root .env.example — copy to .env and fill in secrets
# See backend/.env.example for full backend config
APP_NAME=iYash
```

- [ ] **Step 6: Commit**

```bash
git add docker-compose.yml nginx.conf Makefile backend/Dockerfile frontend/Dockerfile .env.example
git commit -m "chore: add DevOps stubs (Docker, nginx, Makefile)"
```

---

## Task 14: End-State Verification

- [ ] **Step 1: Install Python dependencies**

```powershell
cd backend
pip install -r requirements.txt
```

- [ ] **Step 2: Apply migrations**

```powershell
alembic upgrade head
```

Expected: migration runs cleanly, `iyash.db` exists.

- [ ] **Step 3: Run security tests**

```powershell
pytest tests/ -v
```

Expected: `7 passed`

- [ ] **Step 4: Start the server**

```powershell
uvicorn app.main:app --reload
```

Expected output includes:
```
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000
```

- [ ] **Step 5: Hit health endpoint**

In a new terminal:
```powershell
Invoke-RestMethod http://localhost:8000/api/health
```

Expected: `status: ok  app: iYash`

- [ ] **Step 6: Verify Swagger UI loads**

Open in browser: `http://localhost:8000/api/docs`

Expected: Swagger UI with sections for auth, apps, admin, versions, screenshots, reviews, downloads, health.

- [ ] **Step 7: Final commit**

```bash
git add -A
git commit -m "chore: Phase 1 complete — backend foundation running, all phases scaffolded"
```

---

## Self-Review Checklist

- [x] **Spec coverage:** config.py ✓, database.py ✓, all 7 models ✓, all schemas ✓, security.py ✓, deps.py ✓, main.py ✓, alembic ✓, all stubs ✓, frontend scaffold ✓, CLI scaffold ✓, DevOps stubs ✓
- [x] **No placeholders:** Every step has exact code or exact commands
- [x] **Type consistency:** `decode_token` returns `dict` in security.py; deps.py calls it and reads `payload.get("sub")` — consistent. `AppResponse` references `AppVersionResponse` imported from `app.schemas.app_version` — consistent across Tasks 5 steps 3 and 7.
- [x] **install_instructions** (dict/JSON field) present in App model (Task 4 Step 3) and AppCreate/AppUpdate/AppResponse schemas (Task 5 Step 4) — consistent.
