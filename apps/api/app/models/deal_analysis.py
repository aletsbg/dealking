
from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Boolean,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class DealAnalysis(Base):
    __tablename__ = "deal_analyses"

    __table_args__ = (
        CheckConstraint(
            "demand_score >= 0 AND demand_score <= 20",
            name="ck_deal_analysis_demand_score",
        ),
        CheckConstraint(
            "liquidity_score >= 0 AND liquidity_score <= 15",
            name="ck_deal_analysis_liquidity_score",
        ),
        CheckConstraint(
            "risk_score >= 0 AND risk_score <= 10",
            name="ck_deal_analysis_risk_score",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    listing_id: Mapped[int] = mapped_column(
        ForeignKey("listings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    purchase_price: Mapped[float] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    estimated_market_price: Mapped[float] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    additional_costs: Mapped[float] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=0,
    )

    expected_profit: Mapped[float] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    roi: Mapped[float] = mapped_column(
        Numeric(10, 2),
        nullable=False,
    )

    demand_score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    liquidity_score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    risk_score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    deal_score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    deal_rating: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    meets_minimum_profit: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    maximum_recommended_purchase_price: Mapped[float] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    meets_target_roi: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
    )

    recommendation: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
