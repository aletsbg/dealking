
def sample_listing():
    return {
        "source": "olx",
        "external_id": "TEST-API-001",
        "url": "https://www.olx.bg/",
        "title": "MSI RTX 4070 Gaming X Trio 12GB",
        "description": "Използвана видеокарта RTX 4070",
        "price": 450,
        "currency": "EUR",
        "location": "Sofia",
    }


def test_create_listing(client):
    response = client.post(
        "/listings/",
        json=sample_listing(),
    )

    assert response.status_code == 201
    assert response.json()["external_id"] == "TEST-API-001"
    assert response.json()["price"] == 450


def test_duplicate_listing_returns_409(client):
    payload = sample_listing()

    first_response = client.post("/listings/", json=payload)
    second_response = client.post("/listings/", json=payload)

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_listing_snapshot_table_is_registered(db_session):
    from sqlalchemy import inspect

    inspector = inspect(db_session.bind)
    tables = inspector.get_table_names()

    assert "listings" in tables
    assert "listing_snapshots" in tables
    assert "deal_analyses" in tables


def test_observe_new_listing_creates_snapshot(client, db_session):
    from app.models import ListingSnapshot

    response = client.post(
        "/listings/observe",
        json=sample_listing(),
    )

    assert response.status_code == 200
    assert response.json()["price"] == 450

    snapshots = db_session.query(ListingSnapshot).all()

    assert len(snapshots) == 1
    assert float(snapshots[0].price) == 450


def test_observe_existing_listing_updates_price_and_history(
    client,
    db_session,
):
    from app.models import Listing, ListingSnapshot

    payload = sample_listing()

    first_response = client.post(
        "/listings/observe",
        json=payload,
    )

    assert first_response.status_code == 200

    payload["price"] = 420

    second_response = client.post(
        "/listings/observe",
        json=payload,
    )

    assert second_response.status_code == 200

    listings = db_session.query(Listing).all()
    snapshots = (
        db_session.query(ListingSnapshot)
        .order_by(ListingSnapshot.id)
        .all()
    )

    assert len(listings) == 1
    assert float(listings[0].price) == 420

    assert len(snapshots) == 2
    assert float(snapshots[0].price) == 450
    assert float(snapshots[1].price) == 420


def test_observe_same_price_records_new_snapshot(client, db_session):
    from app.models import ListingSnapshot

    payload = sample_listing()

    client.post("/listings/observe", json=payload)
    client.post("/listings/observe", json=payload)

    snapshots = db_session.query(ListingSnapshot).all()

    assert len(snapshots) == 2
    assert all(float(item.price) == 450 for item in snapshots)


def test_auto_analyze_returns_and_saves_recommendation(
    client,
    db_session,
    monkeypatch,
):
    from app.api import listings as listings_api
    from app.models import DealAnalysis as DealAnalysisModel
    from app.services.market_valuation import MarketValuation

    # Create the listing.
    create_response = client.post(
        "/listings/",
        json=sample_listing(),
    )

    assert create_response.status_code == 201
    listing_id = create_response.json()["id"]

    # Mock market valuation to isolate the API integration.
    monkeypatch.setattr(
        listings_api,
        "estimate_market_price",
        lambda db, listing: MarketValuation(
            status="success",
            estimated_market_price=600.0,
            comparable_count=5,
            lowest_price=550.0,
            highest_price=650.0,
            confidence_score=90,
            confidence_level="high",
        ),
    )

    # Run automatic deal analysis.
    response = client.post(
        f"/listings/{listing_id}/auto-analyze",
        json={
            "additional_costs": 20,
            "demand_score": 15,
            "liquidity_score": 10,
            "risk_score": 2,
        },
    )

    assert response.status_code == 200

    result = response.json()

    # Verify the API response.
    assert result["purchase_price"] == 450
    assert result["estimated_market_price"] == 600
    assert result["expected_profit"] == 130
    assert result["maximum_recommended_purchase_price"] == 483.33
    assert result["meets_target_roi"] is True
    assert result["recommendation"] == "good_deal"

    # Verify persistence in the database.
    saved_analysis = (
        db_session.query(DealAnalysisModel)
        .filter(DealAnalysisModel.listing_id == listing_id)
        .one()
    )

    assert float(
        saved_analysis.maximum_recommended_purchase_price
    ) == 483.33

    assert saved_analysis.meets_target_roi is True
    assert saved_analysis.recommendation == "good_deal"


def test_get_listing_returns_product_features(client):
    create_response = client.post(
        "/listings/",
        json=sample_listing(),
    )

    assert create_response.status_code == 201

    listing_id = create_response.json()["id"]

    response = client.get(f"/listings/{listing_id}")

    assert response.status_code == 200

    result = response.json()

    assert result["category"] == "gpu"
    assert result["product_features"]["brand"] == "MSI"
    assert result["product_features"]["model"] == "RTX 4070"
    assert result["product_features"]["vram_gb"] == 12
