
from dataclasses import dataclass
from statistics import median

from sqlalchemy.orm import Session

from app.models import Listing
from app.services.product_matcher import (
    compare_products,
    extract_product_features,
)


MINIMUM_COMPARABLE_LISTINGS = 3
MINIMUM_MATCH_SCORE = 80


@dataclass
class MarketValuation:
    status: str
    estimated_market_price: float | None
    comparable_count: int
    lowest_price: float | None
    highest_price: float | None


def get_listing_features(listing: Listing) -> dict:
    """
    Extract product specifications from listing title and description.
    """
    return extract_product_features(
        title=listing.title or "",
        description=listing.description or "",
    )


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

    comparable_listings = (
        db.query(Listing)
        .filter(
            Listing.id != listing.id,
            Listing.category == listing.category,
            Listing.currency == listing.currency,
            Listing.price.isnot(None),
            Listing.price > 0,
            Listing.is_active.is_(True),
        )
        .all()
    )

    target_features = get_listing_features(listing)

    matched_listings = []

    for candidate in comparable_listings:
        candidate_features = get_listing_features(candidate)

        match_result = compare_products(
            target_features,
            candidate_features,
        )

        if (
            match_result.matched
            and match_result.similarity_score >= MINIMUM_MATCH_SCORE
        ):
            matched_listings.append(candidate)

    prices = [
        float(item.price)
        for item in matched_listings
    ]

    if len(prices) < MINIMUM_COMPARABLE_LISTINGS:
        return MarketValuation(
            status="insufficient_data",
            estimated_market_price=None,
            comparable_count=len(prices),
            lowest_price=round(min(prices), 2) if prices else None,
            highest_price=round(max(prices), 2) if prices else None,
        )

    return MarketValuation(
        status="success",
        estimated_market_price=round(median(prices), 2),
        comparable_count=len(prices),
        lowest_price=round(min(prices), 2),
        highest_price=round(max(prices), 2),
    )
