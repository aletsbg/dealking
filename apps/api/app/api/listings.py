from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Listing
from app.schemas.listing import ListingCreate, ListingResponse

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
