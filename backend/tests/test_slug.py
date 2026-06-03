from app.utils.slug import slugify


def test_basic_lowercase_and_hyphenate():
    assert slugify("My Cool App") == "my-cool-app"


def test_strips_punctuation_and_collapses():
    assert slugify("Hello,   World!! @2024") == "hello-world-2024"


def test_trims_leading_trailing_hyphens():
    assert slugify("  --Edge-- ") == "edge"


def test_empty_or_symbol_only_falls_back_to_app():
    assert slugify("") == "app"
    assert slugify("!!!") == "app"


def test_unicode_is_dropped_to_ascii():
    assert slugify("Café Münü") == "cafe-munu"
