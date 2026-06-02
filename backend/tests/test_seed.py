from app.models import App, Category, User, Review


def test_run_seed_populates_catalog(db_session, tmp_uploads):
    from seed import run_seed
    result = run_seed(db_session)
    assert result["status"] == "seeded"
    assert db_session.query(App).count() == 8
    assert db_session.query(Category).count() == 6
    assert db_session.query(User).filter(User.is_admin.is_(True)).count() == 1
    assert db_session.query(Review).count() > 0
    # ratings recalculated for every seeded app (all have reviews)
    assert db_session.query(App).filter(App.average_rating > 0).count() == 8


def test_run_seed_is_non_destructive(db_session, tmp_uploads):
    from seed import run_seed
    run_seed(db_session)
    again = run_seed(db_session)
    assert again["status"] == "skipped"
    assert db_session.query(App).count() == 8


def test_run_seed_force_rewipes(db_session, tmp_uploads):
    from seed import run_seed
    run_seed(db_session)
    forced = run_seed(db_session, force=True)
    assert forced["status"] == "seeded"
    assert db_session.query(App).count() == 8


def test_run_seed_reuses_existing_admin_username(db_session, tmp_uploads):
    """A pre-existing account already owning the 'admin' username (e.g. the first
    registered user) must be reused, not duplicated — no UNIQUE(username) crash."""
    from seed import run_seed
    pre = User(username="admin", email="someone@else.com", hashed_password="x", is_admin=True)
    db_session.add(pre); db_session.commit()
    result = run_seed(db_session)
    assert result["status"] == "seeded"
    assert db_session.query(App).count() == 8
    assert db_session.query(User).filter(User.username == "admin").count() == 1
