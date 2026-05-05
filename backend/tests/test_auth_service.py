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
