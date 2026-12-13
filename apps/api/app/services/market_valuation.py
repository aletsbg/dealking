
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass
from statistics import median, quantiles

from sqlalchemy.orm import Session

from app.models import Listing
from app.services.product_matcher import (
    compare_products,
    extract_product_features,
)


MINIMUM_COMPARABLE_LISTINGS = 3
MINIMUM_MATCH_SCORE = 80
MAX_LISTING_AGE_DAYS = 30
OUTLIER_IQR_MULTIPLIER = 1.5


@dataclass
class MarketValuation:
    status: str
    estimated_market_price: float | None
    comparable_count: int
    lowest_price: float | None
    highest_price: float | None
    confidence_score: int = 0
    confidence_level: str = "insufficient"


def get_listing_features(listing: Listing) -> dict:
    """
    Use cached product features when available.
    Fall back to extraction for older listings.
    """
    cached_features = getattr(listing, "product_features", None)

    if (
        isinstance(cached_features, dict)
        and cached_features
        and cached_features.get("category") == listing.category
    ):
        features = dict(cached_features)

        features["ram"] = (
            f'{features["memory_gb"]}GB'
            if features.get("memory_gb") is not None
            else None
        )

        if features.get("storage_capacity_gb") is not None:
            features["storage"] = {
                "capacity_gb": features["storage_capacity_gb"],
                "type": (features.get("storage_type") or "").lower(),
            }
        else:
            features["storage"] = None

        return features

    return extract_product_features(
        title=listing.title or "",
        description=listing.description or "",
        category=listing.category,
    )


def filter_price_outliers(prices: list[float]) -> list[float]:
    """
    Remove extreme prices using the IQR method.

    Do not apply filtering to fewer than four observations.
    """
    if len(prices) < 4:
        return prices.copy()

    q1, _, q3 = quantiles(
        prices,
        n=4,
        method="inclusive",
    )

    iqr = q3 - q1

    lower_bound = q1 - OUTLIER_IQR_MULTIPLIER * iqr
    upper_bound = q3 + OUTLIER_IQR_MULTIPLIER * iqr

    return [
        price
        for price in prices
        if lower_bound <= price <= upper_bound
    ]


def calculate_confidence(
    comparable_count: int,
    similarity_scores: list[float],
    prices: list[float],
) -> tuple[int, str]:
    """
    Calculate a heuristic confidence score from 0 to 100.

    Factors:
    - Number of comparable listings: max 60 points.
    - Average product similarity: max 25 points.
    - Price consistency: max 15 points.
    """

    # 1. Number of comparable listings: maximum 60 points.
    if comparable_count >= 10:
        count_points = 60
    elif comparable_count >= 6:
        count_points = 50
    elif comparable_count >= 4:
        count_points = 40
    else:
        count_points = 30

    # 2. Average product similarity: maximum 25 points.
    average_similarity = (
        sum(similarity_scores) / len(similarity_scores)
        if similarity_scores
        else 0
    )

    if average_similarity >= 95:
        similarity_points = 25
    elif average_similarity >= 90:
        similarity_points = 20
    else:
        similarity_points = 15

    # 3. Price consistency: maximum 15 points.
    average_price = sum(prices) / len(prices)

    if average_price > 0:
        price_variation = (
            (max(prices) - min(prices)) / average_price
        ) * 100
    else:
        price_variation = 100

    if price_variation <= 10:
        consistency_points = 15
    elif price_variation <= 20:
        consistency_points = 10
    elif price_variation <= 30:
        consistency_points = 5
    else:
        consistency_points = 0

    confidence_score = min(
        100,
        count_points + similarity_points + consistency_points,
    )

    if confidence_score >= 80:
        confidence_level = "high"
    elif confidence_score >= 60:
        confidence_level = "medium"
    else:
        confidence_level = "low"

    return confidence_score, confidence_level


def estimate_market_price(
    db: Session,
    listing: Listing,
) -> MarketValuation:

    if not listing.category:
        return MarketValuation(
            status="insufficient_data",
            estimated_market_price=None,
            comparable_count=0,
            lowest_price=None,
            highest_price=None,
        )

    target_features = get_listing_features(listing)

    cutoff_date = datetime.now(timezone.utc) - timedelta(
        days=MAX_LISTING_AGE_DAYS
    )

    comparable_listings = (
        db.query(Listing)
        .filter(
            Listing.id != listing.id,
            Listing.category == listing.category,
            Listing.currency == listing.currency,
            Listing.price.isnot(None),
            Listing.price > 0,
            Listing.is_active.is_(True),
            Listing.last_seen_at >= cutoff_date,
        )
        .all()
    )

    matched_listings = []
    similarity_scores = []

    for candidate in comparable_listings:
        candidate_features = get_listing_features(candidate)

        match_result = compare_products(
            target_features,
            candidate_features,
            category=listing.category,
        )

        if (
            match_result.matched
            and match_result.similarity_score >= MINIMUM_MATCH_SCORE
        ):
            matched_listings.append(candidate)
            similarity_scores.append(
                match_result.similarity_score
            )

    raw_prices = [
        float(item.price)
        for item in matched_listings
    ]

    prices = filter_price_outliers(raw_prices)

    if len(prices) < MINIMUM_COMPARABLE_LISTINGS:
        return MarketValuation(
            status="insufficient_data",
            estimated_market_price=None,
            comparable_count=len(prices),
            lowest_price=round(min(prices), 2) if prices else None,
            highest_price=round(max(prices), 2) if prices else None,
        )

    confidence_score, confidence_level = calculate_confidence(
        comparable_count=len(prices),
        similarity_scores=similarity_scores,
        prices=prices,
    )

    return MarketValuation(
        status="success",
        estimated_market_price=round(median(prices), 2),
        comparable_count=len(prices),
        lowest_price=round(min(prices), 2),
        highest_price=round(max(prices), 2),
        confidence_score=confidence_score,
        confidence_level=confidence_level,
    )
