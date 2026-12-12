from datetime import datetime

from pydantic import BaseModel, ConfigDict, HttpUrl


class ListingCreate(BaseModel):
    source: str = "olx"
    external_id: str
    url: HttpUrl
    title: str
    description: str | None = None
    category: str | None = None
    price: float | None = None
    currency: str = "EUR"
    location: str | None = None
    published_at: datetime | None = None


class ListingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source: str
    external_id: str
    url: str
    title: str
    description: str | None
    category: str | None
    price: float | None
    currency: str
    location: str | None
    published_at: datetime | None
    first_seen_at: datetime
    last_seen_at: datetime
    is_active: bool
    created_at: datetime
    updated_at: datetime
