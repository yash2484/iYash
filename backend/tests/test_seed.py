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
