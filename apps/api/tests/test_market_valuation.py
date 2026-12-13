
from types import SimpleNamespace
from unittest.mock import MagicMock

from app.services.market_valuation import estimate_market_price


def make_listing(
    listing_id,
    title,
    price,
    category="gpu",
    currency="EUR",
    is_active=True,
    product_features=None,
):
    return SimpleNamespace(
        id=listing_id,
        title=title,
        description=None,
        category=category,
        price=price,
        currency=currency,
        is_active=is_active,
        product_features=product_features,
    )


def setup_mock_db(listings):
    db = MagicMock()
    query = db.query.return_value
    query.filter.return_value.all.return_value = listings
    return db, query


def get_compiled_filters(query):
    expressions = query.filter.call_args.args

    return [
        str(expression.compile(compile_kwargs={"literal_binds": True}))
        for expression in expressions
    ]


def test_market_price_uses_median_of_three_comparables():
    target = make_listing(
        1, "MSI RTX 3070 Gaming X Trio 8GB", 500
    )

    comparables = [
        make_listing(2, "ASUS RTX 3070 Dual 8GB", 450),
        make_listing(3, "Gigabyte RTX 3070 Eagle 8GB", 500),
        make_listing(4, "MSI RTX 3070 Ventus 8GB", 550),
    ]

    db, _ = setup_mock_db(comparables)

    result = estimate_market_price(db, target)

    assert result.status == "success"
    assert result.estimated_market_price == 500
    assert result.comparable_count == 3
    assert result.lowest_price == 450
    assert result.highest_price == 550


def test_market_price_requires_at_least_three_comparables():
    target = make_listing(
        1, "MSI RTX 3070 Gaming X Trio 8GB", 500
    )

    comparables = [
        make_listing(2, "ASUS RTX 3070 Dual 8GB", 450),
        make_listing(3, "Gigabyte RTX 3070 Eagle 8GB", 500),
    ]

    db, _ = setup_mock_db(comparables)

    result = estimate_market_price(db, target)

    assert result.status == "insufficient_data"
    assert result.estimated_market_price is None
    assert result.comparable_count == 2


def test_market_price_rejects_different_gpu_models():
    target = make_listing(
        1, "MSI RTX 3070 Gaming X Trio 8GB", 500
    )

    comparables = [
        make_listing(2, "ASUS RTX 3060 12GB", 300),
        make_listing(3, "Gigabyte RTX 3080 10GB", 600),
        make_listing(4, "MSI RTX 3070 Ti 8GB", 550),
    ]

    db, _ = setup_mock_db(comparables)

    result = estimate_market_price(db, target)

    assert result.status == "insufficient_data"
    assert result.comparable_count == 0


def test_market_price_returns_insufficient_data_without_category():
    target = make_listing(
        1, "Unknown computer component", 100, category=None
    )

    db, _ = setup_mock_db([])

    result = estimate_market_price(db, target)

    assert result.status == "insufficient_data"
    assert result.comparable_count == 0


def test_market_valuation_query_filters_currency():
    target = make_listing(
        1, "MSI RTX 3070 8GB", 500, currency="EUR"
    )

    db, query = setup_mock_db([])

    estimate_market_price(db, target)

    filters = get_compiled_filters(query)

    assert any("listings.currency = 'EUR'" in item for item in filters)


def test_market_valuation_query_filters_inactive_listings():
    target = make_listing(
        1, "MSI RTX 3070 8GB", 500
    )

    db, query = setup_mock_db([])

    estimate_market_price(db, target)

    filters = get_compiled_filters(query)

    assert any("listings.is_active IS true" in item for item in filters)


def test_market_valuation_query_filters_missing_and_invalid_prices():
    target = make_listing(
        1, "MSI RTX 3070 8GB", 500
    )

    db, query = setup_mock_db([])

    estimate_market_price(db, target)

    filters = get_compiled_filters(query)

    assert any("listings.price IS NOT NULL" in item for item in filters)
    assert any("listings.price > 0" in item for item in filters)


def test_get_listing_features_uses_cached_features(monkeypatch):
    from app.services import market_valuation

    cached_features = {
        "category": "gpu",
        "brand": "MSI",
        "model": "RTX 4070",
        "gpu": "RTX 4070",
        "gpu_edition": "GAMING X TRIO",
        "vram_gb": 12,
        "condition": "used",
    }

    listing = make_listing(
        17,
        "MSI RTX 4070 Gaming X Trio 12GB",
        450,
        product_features=cached_features,
    )

    def fail_if_extracted(*args, **kwargs):
        raise AssertionError("Extractor should not be called")

    monkeypatch.setattr(
        market_valuation,
        "extract_product_features",
        fail_if_extracted,
    )

    result = market_valuation.get_listing_features(listing)

    assert result["gpu"] == "RTX 4070"
    assert result["vram_gb"] == 12
    assert result["brand"] == "MSI"


def test_get_listing_features_falls_back_when_cache_missing(monkeypatch):
    from app.services import market_valuation

    listing = make_listing(
        18,
        "MSI RTX 4070 Gaming X Trio 12GB",
        450,
    )

    expected_features = {
        "category": "gpu",
        "gpu": "RTX 4070",
        "vram_gb": 12,
    }

    def fake_extract(**kwargs):
        return expected_features

    monkeypatch.setattr(
        market_valuation,
        "extract_product_features",
        fake_extract,
    )

    result = market_valuation.get_listing_features(listing)

    assert result == expected_features


def test_get_listing_features_falls_back_when_category_changes(monkeypatch):
    from app.services import market_valuation

    listing = make_listing(
        19,
        "MSI RTX 4070 Gaming X Trio 12GB",
        450,
        category="desktop_computers",
        product_features={
            "category": "gpu",
            "gpu": "RTX 4070",
        },
    )

    expected_features = {
        "category": "desktop_computers",
        "cpu": "RYZEN 5 5600",
        "gpu": "RTX 4070",
    }

    def fake_extract(**kwargs):
        return expected_features

    monkeypatch.setattr(
        market_valuation,
        "extract_product_features",
        fake_extract,
    )

    result = market_valuation.get_listing_features(listing)

    assert result == expected_features


def test_market_valuation_query_filters_old_listings():
    from app.services.market_valuation import (
        MAX_LISTING_AGE_DAYS,
    )

    target = make_listing(
        1, "MSI RTX 3070 8GB", 500
    )

    db, query = setup_mock_db([])

    estimate_market_price(db, target)

    filters = get_compiled_filters(query)

    assert any(
        "listings.last_seen_at" in item
        and ">=" in item
        for item in filters
    )

    assert MAX_LISTING_AGE_DAYS == 30


def test_filter_price_outliers_removes_extreme_prices():
    from app.services.market_valuation import filter_price_outliers

    prices = [350, 400, 420, 450, 1200]

    result = filter_price_outliers(prices)

    assert result == [350, 400, 420, 450]


def test_filter_price_outliers_preserves_small_samples():
    from app.services.market_valuation import filter_price_outliers

    prices = [350, 400, 1200]

    result = filter_price_outliers(prices)

    assert result == prices


def test_filter_price_outliers_preserves_normal_prices():
    from app.services.market_valuation import filter_price_outliers

    prices = [350, 380, 400, 420, 450]

    result = filter_price_outliers(prices)

    assert result == prices


def test_market_valuation_excludes_extreme_price():
    target = make_listing(
        1, "MSI RTX 3070 Gaming X Trio 8GB", 500
    )

    comparables = [
        make_listing(2, "RTX 3070 8GB", 350),
        make_listing(3, "RTX 3070 8GB", 400),
        make_listing(4, "RTX 3070 8GB", 420),
        make_listing(5, "RTX 3070 8GB", 1200),
    ]

    db, _ = setup_mock_db(comparables)

    result = estimate_market_price(db, target)

    assert result.status == "success"
    assert result.comparable_count == 3
    assert result.estimated_market_price == 400
    assert result.lowest_price == 350
    assert result.highest_price == 420


from app.services.market_valuation import calculate_confidence


def test_confidence_is_high_for_many_similar_listings():
    score, level = calculate_confidence(
        comparable_count=12,
        similarity_scores=[95, 96, 98, 97, 95, 99, 96, 97, 98, 95, 96, 97],
        prices=[390, 395, 400, 398, 402, 397, 401, 396, 399, 403, 394, 400],
    )

    assert score == 100
    assert level == "high"


def test_confidence_is_lower_for_volatile_prices():
    score, level = calculate_confidence(
        comparable_count=3,
        similarity_scores=[80, 82, 85],
        prices=[300, 400, 500],
    )

    assert score < 80
    assert level in ("low", "medium")


def test_confidence_increases_with_more_comparables():
    few_score, _ = calculate_confidence(
        comparable_count=3,
        similarity_scores=[90, 90, 90],
        prices=[390, 400, 410],
    )

    many_score, _ = calculate_confidence(
        comparable_count=10,
        similarity_scores=[90] * 10,
        prices=[390, 400, 410, 395, 405, 398, 402, 397, 403, 400],
    )

    assert many_score > few_score
