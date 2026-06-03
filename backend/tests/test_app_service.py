import pytest
from fastapi import HTTPException
from app.services import app_service
from app.schemas import AppCreate, AppUpdate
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


def _publish(db, app, **kw):
    app.is_published = True
    for k, v in kw.items():
        setattr(app, k, v)
    db.commit()


def test_list_apps_excludes_drafts_for_anonymous(db_session):
    admin = _admin(db_session)
    a = app_service.create_app(db_session, AppCreate(name="Live"), admin.id)
    _publish(db_session, a)
    app_service.create_app(db_session, AppCreate(name="Hidden"), admin.id)
    page = app_service.list_apps(
        db_session, page=1, limit=20, category=None, sort="newest",
        featured=None, include_unpublished=False, viewer=None,
    )
    assert page.total == 1
    assert page.items[0].slug == "live"
    assert page.pages == 1


def test_list_apps_admin_include_unpublished(db_session):
    admin = _admin(db_session)
    a = app_service.create_app(db_session, AppCreate(name="Live"), admin.id)
    _publish(db_session, a)
    app_service.create_app(db_session, AppCreate(name="Hidden"), admin.id)
    page = app_service.list_apps(
        db_session, page=1, limit=20, category=None, sort="newest",
        featured=None, include_unpublished=True, viewer=admin,
    )
    assert page.total == 2


def test_list_apps_pagination_math(db_session):
    admin = _admin(db_session)
    for i in range(5):
        a = app_service.create_app(db_session, AppCreate(name=f"App{i}"), admin.id)
        _publish(db_session, a)
    page = app_service.list_apps(
        db_session, page=2, limit=2, category=None, sort="newest",
        featured=None, include_unpublished=False, viewer=None,
    )
    assert page.total == 5
    assert page.pages == 3
    assert page.page == 2
    assert len(page.items) == 2


def test_list_apps_featured_filter_and_sort_name(db_session):
    admin = _admin(db_session)
    a = app_service.create_app(db_session, AppCreate(name="Zebra"), admin.id)
    _publish(db_session, a, is_featured=True)
    b = app_service.create_app(db_session, AppCreate(name="Alpha"), admin.id)
    _publish(db_session, b)
    feat = app_service.list_apps(
        db_session, page=1, limit=20, category=None, sort="name",
        featured=True, include_unpublished=False, viewer=None,
    )
    assert [i.slug for i in feat.items] == ["zebra"]


def test_list_apps_unknown_category_returns_empty(db_session):
    admin = _admin(db_session)
    a = app_service.create_app(db_session, AppCreate(name="C"), admin.id)
    _publish(db_session, a)
    page = app_service.list_apps(
        db_session, page=1, limit=20, category="ghost", sort="newest",
        featured=None, include_unpublished=False, viewer=None,
    )
    assert page.total == 0


def test_search_matches_name_tagline_description_and_ranks(db_session):
    admin = _admin(db_session)
    a = app_service.create_app(db_session, AppCreate(name="Calculator", tagline="math"), admin.id)
    _publish(db_session, a)
    b = app_service.create_app(db_session, AppCreate(name="Notes", tagline="a calc helper"), admin.id)
    _publish(db_session, b)
    c = app_service.create_app(db_session, AppCreate(name="Other", description="contains calc word"), admin.id)
    _publish(db_session, c)
    res = app_service.search_apps(db_session, "calc", page=1, limit=20, viewer=None)
    slugs = [i.slug for i in res.items]
    assert slugs[0] == "calculator"  # name match ranks first
    assert set(slugs) == {"calculator", "notes", "other"}
    assert res.total == 3


def test_search_excludes_drafts_for_anonymous(db_session):
    admin = _admin(db_session)
    app_service.create_app(db_session, AppCreate(name="Calc Draft"), admin.id)
    res = app_service.search_apps(db_session, "calc", page=1, limit=20, viewer=None)
    assert res.total == 0


def test_search_empty_query_returns_empty(db_session):
    res = app_service.search_apps(db_session, "   ", page=1, limit=20, viewer=None)
    assert res.total == 0


def test_update_app_partial_and_publish_toggle(db_session):
    admin = _admin(db_session)
    a = app_service.create_app(db_session, AppCreate(name="Edit Me"), admin.id)
    updated = app_service.update_app(
        db_session, "edit-me", AppUpdate(tagline="new tag", is_published=True)
    )
    assert updated.tagline == "new tag"
    assert updated.is_published is True
    assert updated.name == "Edit Me"  # untouched


def test_update_app_unknown_category_404(db_session):
    admin = _admin(db_session)
    app_service.create_app(db_session, AppCreate(name="Edit2"), admin.id)
    with pytest.raises(HTTPException) as exc:
        app_service.update_app(db_session, "edit2", AppUpdate(category_id=777))
    assert exc.value.detail["code"] == "CATEGORY_NOT_FOUND"


def test_update_app_unknown_slug_404(db_session):
    with pytest.raises(HTTPException) as exc:
        app_service.update_app(db_session, "ghost", AppUpdate(tagline="x"))
    assert exc.value.detail["code"] == "APP_NOT_FOUND"


def test_delete_app_removes_row(db_session):
    admin = _admin(db_session)
    app_service.create_app(db_session, AppCreate(name="Kill Me"), admin.id)
    app_service.delete_app(db_session, "kill-me")
    assert db_session.query(App).filter(App.slug == "kill-me").first() is None


def test_list_categories_with_counts(db_session):
    admin = _admin(db_session)
    cat = Category(name="Tools", slug="tools")
    empty = Category(name="Empty", slug="empty")
    db_session.add_all([cat, empty])
    db_session.commit()
    db_session.refresh(cat)
    a = app_service.create_app(db_session, AppCreate(name="T1", category_id=cat.id), admin.id)
    _publish(db_session, a)
    cats = app_service.list_categories(db_session)
    by_slug = {c.slug: c for c in cats}
    assert by_slug["tools"].app_count == 1
    assert by_slug["empty"].app_count == 0


def test_delete_app_continues_cleanup_when_one_file_fails(db_session, monkeypatch):
    admin = _admin(db_session)
    a = app_service.create_app(db_session, AppCreate(name="Has Files"), admin.id)
    a.icon_url = "/uploads/icons/icon.png"
    db_session.commit()
    attempted = []

    def fake_delete(url):
        attempted.append(url)
        raise OSError("locked")

    monkeypatch.setattr(app_service.file_service, "delete_file", fake_delete)
    # Must NOT raise even though delete_file always fails:
    app_service.delete_app(db_session, "has-files")
    assert db_session.query(App).filter(App.slug == "has-files").first() is None
    assert attempted == ["/uploads/icons/icon.png"]


def test_get_app_any_returns_draft_without_viewer(db_session):
    admin = _admin(db_session)
    app_service.create_app(db_session, AppCreate(name="Draftish"), admin.id)  # unpublished
    got = app_service.get_app_any(db_session, "draftish")
    assert got.slug == "draftish"


def test_get_app_any_unknown_slug_404(db_session):
    with pytest.raises(HTTPException) as exc:
        app_service.get_app_any(db_session, "nope")
    assert exc.value.status_code == 404
    assert exc.value.detail["code"] == "APP_NOT_FOUND"
