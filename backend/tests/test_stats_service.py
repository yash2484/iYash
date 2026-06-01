def test_stats_schemas_importable():
    from app.schemas import (
        StatsOverview, TopApp, TopApps, DownloadsTimePoint, CategoryBreakdownItem,
    )
    o = StatsOverview(total_apps=1, published_apps=1, total_downloads=0,
                      total_reviews=0, average_rating=0.0, total_users=1)
    assert o.total_apps == 1
