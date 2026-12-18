
from pydantic import BaseModel, Field


class DealAnalyzeRequest(BaseModel):
    estimated_market_price: float = Field(gt=0)
    additional_costs: float = Field(default=0, ge=0)

    demand_score: int = Field(ge=0, le=20)
    liquidity_score: int = Field(ge=0, le=15)
    risk_score: int = Field(ge=0, le=10)


class AutoDealAnalyzeRequest(BaseModel):
    additional_costs: float = Field(default=0, ge=0)

    demand_score: int = Field(ge=0, le=20)
    liquidity_score: int = Field(ge=0, le=15)
    risk_score: int = Field(ge=0, le=10)


class DealAnalyzeResponse(BaseModel):
    purchase_price: float
    estimated_market_price: float
    additional_costs: float
    expected_profit: float
    roi: float
    deal_score: int
    deal_rating: str
    meets_minimum_profit: bool

    maximum_recommended_purchase_price: float
    meets_target_roi: bool
    recommendation: str


class MarketValuationResponse(BaseModel):
    status: str
    estimated_market_price: float | None
    comparable_count: int
    lowest_price: float | None
    highest_price: float | None


from datetime import datetime
from pydantic import ConfigDict


class DealAnalysisHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    listing_id: int
    purchase_price: float
    estimated_market_price: float
    additional_costs: float
    expected_profit: float
    roi: float
    demand_score: int
    liquidity_score: int
    risk_score: int
    deal_score: int
    deal_rating: str
    meets_minimum_profit: bool
    maximum_recommended_purchase_price: float
    meets_target_roi: bool
    recommendation: str
    created_at: datetime
