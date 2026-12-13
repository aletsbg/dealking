
from dataclasses import dataclass


MINIMUM_EXPECTED_PROFIT = 50.0


@dataclass
class DealAnalysis:
    purchase_price: float
    estimated_market_price: float
    additional_costs: float
    expected_profit: float
    roi: float
    deal_score: int
    deal_rating: str
    meets_minimum_profit: bool


def calculate_deal_score(
    expected_profit: float,
    roi: float,
    demand_score: int,
    liquidity_score: int,
    risk_score: int,
) -> tuple[int, str]:

    # Validate scoring inputs
    if not 0 <= demand_score <= 20:
        raise ValueError("Demand score must be between 0 and 20.")

    if not 0 <= liquidity_score <= 15:
        raise ValueError("Liquidity score must be between 0 and 15.")

    if not 0 <= risk_score <= 10:
        raise ValueError("Risk score must be between 0 and 10.")

    # Profit: maximum 30 points
    profit_points = min(max(expected_profit / 10, 0), 30)

    # ROI: maximum 25 points
    roi_points = min(max(roi / 2, 0), 25)

    total_score = (
        profit_points
        + roi_points
        + demand_score
        + liquidity_score
        + risk_score
    )

    score = round(total_score)

    # Minimum profit requirement
    if expected_profit < MINIMUM_EXPECTED_PROFIT:
        score = min(score, 39)
        rating = "Below minimum profit"
    elif score >= 85:
        rating = "Excellent"
    elif score >= 70:
        rating = "Very good"
    elif score >= 55:
        rating = "Average"
    elif score >= 40:
        rating = "Risky"
    else:
        rating = "Unattractive"

    return score, rating


def analyze_deal(
    purchase_price: float,
    estimated_market_price: float,
    additional_costs: float,
    demand_score: int,
    liquidity_score: int,
    risk_score: int,
) -> DealAnalysis:

    if purchase_price <= 0:
        raise ValueError("Purchase price must be greater than zero.")

    if estimated_market_price < 0:
        raise ValueError("Market price cannot be negative.")

    if additional_costs < 0:
        raise ValueError("Additional costs cannot be negative.")

    expected_profit = (
        estimated_market_price - purchase_price - additional_costs
    )

    roi = (expected_profit / purchase_price) * 100

    deal_score, deal_rating = calculate_deal_score(
        expected_profit=expected_profit,
        roi=roi,
        demand_score=demand_score,
        liquidity_score=liquidity_score,
        risk_score=risk_score,
    )

    return DealAnalysis(
        purchase_price=round(purchase_price, 2),
        estimated_market_price=round(estimated_market_price, 2),
        additional_costs=round(additional_costs, 2),
        expected_profit=round(expected_profit, 2),
        roi=round(roi, 2),
        deal_score=deal_score,
        deal_rating=deal_rating,
        meets_minimum_profit=expected_profit >= MINIMUM_EXPECTED_PROFIT,
    )
