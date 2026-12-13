
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Listing

from app.schemas.listing import ListingCreate, ListingResponse
from app.schemas.deal import (
    DealAnalyzeRequest,
    DealAnalyzeResponse,
    MarketValuationResponse,
    AutoDealAnalyzeRequest,
)

from app.services.deal_analyzer import analyze_deal
from app.services.market_valuation import estimate_market_price


router = APIRouter(prefix="/listings", tags=["Listings"])


@router.post("/", response_model=ListingResponse, status_code=201)
def create_listing(
    listing_data: ListingCreate,
    db: Session = Depends(get_db),
):
    # Prevent duplicate listings from the same source
    existing = db.query(Listing).filter(
        Listing.source == listing_data.source,
        Listing.external_id == listing_data.external_id,
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="This listing already exists.",
        )

    listing = Listing(
        **{
            **listing_data.model_dump(exclude={"url"}),
            "url": str(listing_data.url),
        }
    )

    db.add(listing)
    db.commit()
    db.refresh(listing)

    return listing


@router.get("/", response_model=list[ListingResponse])
def get_listings(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return (
        db.query(Listing)
        .order_by(Listing.first_seen_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.post("/{listing_id}/analyze", response_model=DealAnalyzeResponse)
def analyze_listing(
    listing_id: int,
    analysis_data: DealAnalyzeRequest,
    db: Session = Depends(get_db),
):
    listing = db.query(Listing).filter(
        Listing.id == listing_id
    ).first()

    if not listing:
        raise HTTPException(
            status_code=404,
            detail="Listing not found.",
        )

    if listing.price is None or listing.price <= 0:
        raise HTTPException(
            status_code=422,
            detail="Listing does not have a valid purchase price.",
        )

    try:
        result = analyze_deal(
            purchase_price=float(listing.price),
            estimated_market_price=analysis_data.estimated_market_price,
            additional_costs=analysis_data.additional_costs,
            demand_score=analysis_data.demand_score,
            liquidity_score=analysis_data.liquidity_score,
            risk_score=analysis_data.risk_score,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        )

    return result


@router.get(
    "/{listing_id}/valuation",
    response_model=MarketValuationResponse,
)
def get_listing_valuation(
    listing_id: int,
    db: Session = Depends(get_db),
):
    listing = db.query(Listing).filter(
        Listing.id == listing_id
    ).first()

    if not listing:
        raise HTTPException(
            status_code=404,
            detail="Listing not found.",
        )

    result = estimate_market_price(db, listing)

    return result


@router.post(
    "/{listing_id}/auto-analyze",
    response_model=DealAnalyzeResponse,
)
def auto_analyze_listing(
    listing_id: int,
    analysis_data: AutoDealAnalyzeRequest,
    db: Session = Depends(get_db),
):
    # Find listing
    listing = db.query(Listing).filter(
        Listing.id == listing_id
    ).first()

    if not listing:
        raise HTTPException(
            status_code=404,
            detail="Listing not found.",
        )

    # Validate purchase price
    if listing.price is None or listing.price <= 0:
        raise HTTPException(
            status_code=422,
            detail="Listing does not have a valid purchase price.",
        )

    # Automatically estimate market price
    valuation = estimate_market_price(db, listing)

    # Stop if there is insufficient market data
    if (
        valuation.status != "success"
        or valuation.estimated_market_price is None
    ):
        raise HTTPException(
            status_code=422,
            detail={
                "message": (
                    "Insufficient comparable listings "
                    "for reliable market valuation."
                ),
                "valuation": {
                    "status": valuation.status,
                    "comparable_count": valuation.comparable_count,
                    "lowest_price": valuation.lowest_price,
                    "highest_price": valuation.highest_price,
                },
            },
        )

    # Calculate deal profitability using automatic market valuation
    try:
        result = analyze_deal(
            purchase_price=float(listing.price),
            estimated_market_price=float(
                valuation.estimated_market_price
            ),
            additional_costs=analysis_data.additional_costs,
            demand_score=analysis_data.demand_score,
            liquidity_score=analysis_data.liquidity_score,
            risk_score=analysis_data.risk_score,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=422,
            detail=str(error),
        )

    return result
