
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Listing
from app.models import DealAnalysis as DealAnalysisModel
from app.models import ListingSnapshot

from app.schemas.listing import ListingCreate, ListingResponse
from app.schemas.deal import (
    DealAnalyzeRequest,
    DealAnalyzeResponse,
    MarketValuationResponse,
    AutoDealAnalyzeRequest,
    DealAnalysisHistoryResponse,
)

from app.services.product_classifier import product_classifier
from app.services.product_feature_extractor import product_feature_extractor
from app.services.deal_analyzer import analyze_deal
from app.services.market_valuation import estimate_market_price


router = APIRouter(prefix="/listings", tags=["Listings"])
logger = logging.getLogger(__name__)


def save_deal_analysis(
    db: Session,
    listing_id: int,
    result,
    analysis_data,
):
    analysis = DealAnalysisModel(
        listing_id=listing_id,
        purchase_price=result.purchase_price,
        estimated_market_price=result.estimated_market_price,
        additional_costs=result.additional_costs,
        expected_profit=result.expected_profit,
        roi=result.roi,
        demand_score=analysis_data.demand_score,
        liquidity_score=analysis_data.liquidity_score,
        risk_score=analysis_data.risk_score,
        deal_score=result.deal_score,
        deal_rating=result.deal_rating,
        meets_minimum_profit=result.meets_minimum_profit,
        maximum_recommended_purchase_price=(
            result.maximum_recommended_purchase_price
        ),
        meets_target_roi=result.meets_target_roi,
        recommendation=result.recommendation,
    )

    try:
        db.add(analysis)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to save deal analysis.",
        )

    return analysis


def prepare_listing_data(listing_data: ListingCreate) -> dict:
    listing_payload = listing_data.model_dump(exclude={"url"})

    if not listing_payload.get("category"):
        listing_payload["category"] = product_classifier.classify(
            title=listing_data.title,
            description=listing_data.description,
        )

    product_features = product_feature_extractor.extract(
        title=listing_data.title,
        description=listing_data.description,
        category=listing_payload["category"],
    )

    return {
        **listing_payload,
        "url": str(listing_data.url),
        "product_features": product_features,
    }


@router.post("/", response_model=ListingResponse, status_code=201)
def create_listing(
    listing_data: ListingCreate,
    db: Session = Depends(get_db),
):
    existing = db.query(Listing).filter(
        Listing.source == listing_data.source,
        Listing.external_id == listing_data.external_id,
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="This listing already exists.",
        )

    listing = Listing(**prepare_listing_data(listing_data))

    db.add(listing)
    db.commit()
    db.refresh(listing)

    return listing


@router.post("/observe", response_model=ListingResponse, status_code=200)
def observe_listing(
    listing_data: ListingCreate,
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)

    try:
        listing = db.query(Listing).filter(
            Listing.source == listing_data.source,
            Listing.external_id == listing_data.external_id,
        ).first()

        if listing is None:
            listing = Listing(**prepare_listing_data(listing_data))
            db.add(listing)
            db.flush()
        else:
            listing_data_payload = prepare_listing_data(listing_data)

            for field, value in listing_data_payload.items():
                setattr(listing, field, value)

            listing.last_seen_at = now
            listing.is_active = True

        snapshot = ListingSnapshot(
            listing_id=listing.id,
            observed_at=now,
            price=listing_data.price,
            is_active=True,
        )

        db.add(snapshot)
        db.commit()
        db.refresh(listing)

        return listing

    except SQLAlchemyError:
        logger.exception("Failed to record listing observation")
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to record listing observation.",
        )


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


@router.get("/{listing_id}")
def get_listing(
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

    response = ListingResponse.model_validate(listing).model_dump()
    response["product_features"] = listing.product_features or {}

    return response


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

    save_deal_analysis(
        db=db,
        listing_id=listing.id,
        result=result,
        analysis_data=analysis_data,
    )

    return result


@router.get(
    "/{listing_id}/analyses",
    response_model=list[DealAnalysisHistoryResponse],
)
def get_listing_analyses(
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

    return (
        db.query(DealAnalysisModel)
        .filter(DealAnalysisModel.listing_id == listing_id)
        .order_by(DealAnalysisModel.created_at.desc())
        .all()
    )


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

    return estimate_market_price(db, listing)


@router.post(
    "/{listing_id}/auto-analyze",
    response_model=DealAnalyzeResponse,
)
def auto_analyze_listing(
    listing_id: int,
    analysis_data: AutoDealAnalyzeRequest,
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

    valuation = estimate_market_price(db, listing)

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

    save_deal_analysis(
        db=db,
        listing_id=listing.id,
        result=result,
        analysis_data=analysis_data,
    )

    return result
