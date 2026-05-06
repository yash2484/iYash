import pytest
from fastapi import HTTPException
from app.services import auth_service
from app.schemas import UserCreate, OAuthUserInfo
from app.models import User
from app.utils.security import decode_token, create_access_token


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
