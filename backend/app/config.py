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

    # OAuth — placeholder until registered with provider. See docs/EXTERNAL_SERVICES.md §1.
    # Empty CLIENT_ID makes /api/auth/google/login return 503 OAUTH_NOT_CONFIGURED.
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost/api/auth/google/callback"

    # OAuth — placeholder until registered with provider. See docs/EXTERNAL_SERVICES.md §2.
    # Empty CLIENT_ID makes /api/auth/github/login return 503 OAUTH_NOT_CONFIGURED.
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""
    GITHUB_REDIRECT_URI: str = "http://localhost/api/auth/github/callback"

    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 500

    SEED_ADMIN_USERNAME: str = "admin"
    SEED_ADMIN_EMAIL: str = "admin@iyash.local"
    SEED_ADMIN_PASSWORD: str = "changeme123"


@lru_cache
def get_settings() -> Settings:
    return Settings()
