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


@pytest.fixture()
def tmp_uploads(tmp_path, monkeypatch):
    """Point UPLOAD_DIR at a temp dir so file tests never touch real uploads/.
    Yields the Path. Clears the get_settings lru_cache before and after."""
    from app.config import get_settings

    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
    get_settings.cache_clear()
    try:
        yield tmp_path
    finally:
        get_settings.cache_clear()
