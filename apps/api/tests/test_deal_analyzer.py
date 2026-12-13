
import pytest

from app.services.deal_analyzer import (
    analyze_deal,
    calculate_deal_score,
)


def test_calculates_expected_profit():
    result = analyze_deal(
        purchase_price=400,
        estimated_market_price=600,
        additional_costs=50,
        demand_score=15,
        liquidity_score=10,
        risk_score=3,
    )

    assert result.expected_profit == 150


def test_calculates_roi():
    result = analyze_deal(
        purchase_price=400,
        estimated_market_price=600,
        additional_costs=50,
        demand_score=15,
        liquidity_score=10,
        risk_score=3,
    )

    assert result.roi == 37.5


def test_high_risk_reduces_deal_score():
    low_risk_score, _ = calculate_deal_score(
        expected_profit=150,
        roi=37.5,
        demand_score=15,
        liquidity_score=10,
        risk_score=0,
    )

    high_risk_score, _ = calculate_deal_score(
        expected_profit=150,
        roi=37.5,
        demand_score=15,
        liquidity_score=10,
        risk_score=10,
    )

    assert low_risk_score > high_risk_score


def test_minimum_profit_requirement():
    result = analyze_deal(
        purchase_price=400,
        estimated_market_price=440,
        additional_costs=0,
        demand_score=20,
        liquidity_score=15,
        risk_score=0,
    )

    assert result.meets_minimum_profit is False
    assert result.deal_score <= 39
    assert result.deal_rating == "Below minimum profit"


def test_deal_meets_minimum_profit():
    result = analyze_deal(
        purchase_price=400,
        estimated_market_price=500,
        additional_costs=0,
        demand_score=20,
        liquidity_score=15,
        risk_score=0,
    )

    assert result.meets_minimum_profit is True
    assert result.expected_profit == 100


@pytest.mark.parametrize(
    "purchase_price,market_price,costs",
    [
        (0, 500, 20),
        (-100, 500, 20),
        (500, -100, 20),
        (500, 600, -20),
    ],
)
def test_invalid_prices_and_costs_raise_error(
    purchase_price,
    market_price,
    costs,
):
    with pytest.raises(ValueError):
        analyze_deal(
            purchase_price=purchase_price,
            estimated_market_price=market_price,
            additional_costs=costs,
            demand_score=10,
            liquidity_score=10,
            risk_score=5,
        )


@pytest.mark.parametrize(
    "demand,liquidity,risk",
    [
        (-1, 10, 5),
        (21, 10, 5),
        (10, -1, 5),
        (10, 16, 5),
        (10, 10, -1),
        (10, 10, 11),
    ],
)
def test_invalid_scores_raise_error(demand, liquidity, risk):
    with pytest.raises(ValueError):
        calculate_deal_score(
            expected_profit=100,
            roi=25,
            demand_score=demand,
            liquidity_score=liquidity,
            risk_score=risk,
        )


def test_excellent_deal_scenario():
    result = analyze_deal(
        purchase_price=300,
        estimated_market_price=500,
        additional_costs=30,
        demand_score=20,
        liquidity_score=15,
        risk_score=0,
    )

    assert result.expected_profit == 170
    assert result.roi == 56.67
    assert result.deal_rating == "Excellent"
    assert result.meets_minimum_profit is True


def test_small_profit_scenario():
    result = analyze_deal(
        purchase_price=400,
        estimated_market_price=470,
        additional_costs=20,
        demand_score=15,
        liquidity_score=10,
        risk_score=3,
    )

    assert result.expected_profit == 50
    assert result.roi == 12.5
    assert result.meets_minimum_profit is True


def test_loss_making_deal_scenario():
    result = analyze_deal(
        purchase_price=450,
        estimated_market_price=500,
        additional_costs=70,
        demand_score=15,
        liquidity_score=10,
        risk_score=2,
    )

    assert result.expected_profit == -20
    assert result.roi == -4.44
    assert result.meets_minimum_profit is False
    assert result.deal_rating == "Below minimum profit"


def test_high_risk_profitable_deal_scenario():
    low_risk = analyze_deal(
        purchase_price=300,
        estimated_market_price=600,
        additional_costs=30,
        demand_score=20,
        liquidity_score=15,
        risk_score=0,
    )

    high_risk = analyze_deal(
        purchase_price=300,
        estimated_market_price=600,
        additional_costs=30,
        demand_score=20,
        liquidity_score=15,
        risk_score=10,
    )

    assert high_risk.expected_profit == 270
    assert high_risk.roi == 90
    assert low_risk.deal_score - high_risk.deal_score == 10
