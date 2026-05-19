import pytest
from fastapi import HTTPException
from app.services import app_service
from app.schemas import AppCreate
from app.models import User, Category, App


def _admin(db):
    u = User(username="admin", email="a@e.com", hashed_password="x", is_admin=True)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def test_create_app_generates_slug_and_sets_creator(db_session):
    admin = _admin(db_session)
    app = app_service.create_app(
        db_session, AppCreate(name="My Cool App", tagline="t"), admin.id
    )
    assert app.id is not None
    assert app.slug == "my-cool-app"
    assert app.created_by == admin.id
    assert app.is_published is False


def test_create_app_slug_collision_gets_suffix(db_session):
    admin = _admin(db_session)
    a1 = app_service.create_app(db_session, AppCreate(name="Dupe"), admin.id)
    a2 = app_service.create_app(db_session, AppCreate(name="Dupe"), admin.id)
    a3 = app_service.create_app(db_session, AppCreate(name="Dupe"), admin.id)
    assert a1.slug == "dupe"
    assert a2.slug == "dupe-2"
    assert a3.slug == "dupe-3"


def test_create_app_unknown_category_raises_404(db_session):
    admin = _admin(db_session)
    with pytest.raises(HTTPException) as exc:
        app_service.create_app(db_session, AppCreate(name="X", category_id=999), admin.id)
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "CATEGORY_NOT_FOUND"


def test_create_app_valid_category_ok(db_session):
    admin = _admin(db_session)
    cat = Category(name="Tools", slug="tools")
    db_session.add(cat)
    db_session.commit()
    db_session.refresh(cat)
    app = app_service.create_app(db_session, AppCreate(name="Y", category_id=cat.id), admin.id)
    assert app.category_id == cat.id


def _user(db, admin=False):
    u = User(username=f"u{admin}", email=f"u{admin}@e.com", hashed_password="x", is_admin=admin)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def test_get_app_published_visible_to_anonymous(db_session):
    admin = _admin(db_session)
    created = app_service.create_app(db_session, AppCreate(name="Pub"), admin.id)
    created.is_published = True
    db_session.commit()
    got = app_service.get_app(db_session, "pub", None)
    assert got.id == created.id


def test_get_app_draft_hidden_from_anonymous_404(db_session):
    admin = _admin(db_session)
    app_service.create_app(db_session, AppCreate(name="Draft"), admin.id)
    with pytest.raises(HTTPException) as exc:
        app_service.get_app(db_session, "draft", None)
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "APP_NOT_FOUND"


def test_get_app_draft_visible_to_admin(db_session):
    admin = _admin(db_session)
    app_service.create_app(db_session, AppCreate(name="Draft2"), admin.id)
    got = app_service.get_app(db_session, "draft2", admin)
    assert got.slug == "draft2"


def test_get_app_unknown_slug_404(db_session):
    with pytest.raises(HTTPException) as exc:
        app_service.get_app(db_session, "nope", None)
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "APP_NOT_FOUND"
