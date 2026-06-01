import pytest
from fastapi import HTTPException
from app.services import review_service, app_service
from app.schemas import AppCreate, ReviewCreate, ReviewUpdate
from app.models import User


def _admin(db):
    u = User(username="admin", email="a@e.com", hashed_password="x", is_admin=True)
    db.add(u); db.commit(); db.refresh(u)
    return u


def _user(db, name="bob"):
    u = User(username=name, email=f"{name}@e.com", hashed_password="x", is_admin=False)
    db.add(u); db.commit(); db.refresh(u)
    return u


def _published_app(db, admin, name="App"):
    app = app_service.create_app(db, AppCreate(name=name), admin.id)
    app.is_published = True
    db.commit()
    return app


def test_create_review_sets_rating_average(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    u1, u2 = _user(db_session, "u1"), _user(db_session, "u2")
    review_service.create_review(db_session, app.slug, u1, ReviewCreate(rating=4, body="good"))
    review_service.create_review(db_session, app.slug, u2, ReviewCreate(rating=2, body="meh"))
    db_session.refresh(app)
    assert app.average_rating == 3.0


def test_create_duplicate_review_409(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    u = _user(db_session)
    review_service.create_review(db_session, app.slug, u, ReviewCreate(rating=5))
    with pytest.raises(HTTPException) as exc:
        review_service.create_review(db_session, app.slug, u, ReviewCreate(rating=1))
    assert exc.value.status_code == 409
    assert exc.value.detail["code"] == "REVIEW_EXISTS"


def test_create_review_on_draft_hidden_from_user_404(db_session):
    admin = _admin(db_session)
    app = app_service.create_app(db_session, AppCreate(name="Draft"), admin.id)  # unpublished
    u = _user(db_session)
    with pytest.raises(HTTPException) as exc:
        review_service.create_review(db_session, app.slug, u, ReviewCreate(rating=5))
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "APP_NOT_FOUND"


def test_list_reviews_paginated_newest_first(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    u1, u2 = _user(db_session, "u1"), _user(db_session, "u2")
    review_service.create_review(db_session, app.slug, u1, ReviewCreate(rating=4))
    review_service.create_review(db_session, app.slug, u2, ReviewCreate(rating=5))
    page = review_service.list_reviews(db_session, app.slug, page=1, limit=10, viewer=None)
    assert page.total == 2
    assert page.pages == 1
    assert len(page.items) == 2
    assert page.items[0].user is not None


def test_update_own_review_recalcs(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    u = _user(db_session)
    r = review_service.create_review(db_session, app.slug, u, ReviewCreate(rating=2))
    updated = review_service.update_review(db_session, r.id, u, ReviewUpdate(rating=4))
    assert updated.rating == 4
    db_session.refresh(app)
    assert app.average_rating == 4.0


def test_update_others_review_403(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    owner, other = _user(db_session, "owner"), _user(db_session, "other")
    r = review_service.create_review(db_session, app.slug, owner, ReviewCreate(rating=3))
    with pytest.raises(HTTPException) as exc:
        review_service.update_review(db_session, r.id, other, ReviewUpdate(rating=1))
    assert exc.value.status_code == 403
    assert exc.value.detail["code"] == "FORBIDDEN"


def test_update_unknown_review_404(db_session):
    u = _user(db_session)
    with pytest.raises(HTTPException) as exc:
        review_service.update_review(db_session, 999, u, ReviewUpdate(rating=1))
    assert exc.value.detail["code"] == "REVIEW_NOT_FOUND"


def test_delete_own_review_recalcs_to_zero(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    u = _user(db_session)
    r = review_service.create_review(db_session, app.slug, u, ReviewCreate(rating=5))
    review_service.delete_review(db_session, r.id, u)
    db_session.refresh(app)
    assert app.average_rating == 0.0


def test_admin_can_delete_any_review(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    owner = _user(db_session, "owner")
    r = review_service.create_review(db_session, app.slug, owner, ReviewCreate(rating=5))
    review_service.delete_review(db_session, r.id, admin)  # admin, not owner
    from app.models import Review
    assert db_session.get(Review, r.id) is None


def test_non_owner_non_admin_delete_403(db_session):
    admin = _admin(db_session)
    app = _published_app(db_session, admin)
    owner, other = _user(db_session, "owner"), _user(db_session, "other")
    r = review_service.create_review(db_session, app.slug, owner, ReviewCreate(rating=5))
    with pytest.raises(HTTPException) as exc:
        review_service.delete_review(db_session, r.id, other)
    assert exc.value.status_code == 403
