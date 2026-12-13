
"""add deal recommendation fields

Revision ID: 9f792f5d07a0
Revises: 538f6a4472b5
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9f792f5d07a0"
down_revision: Union[str, Sequence[str], None] = "538f6a4472b5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add columns as nullable to support existing records.
    op.add_column(
        "deal_analyses",
        sa.Column(
            "maximum_recommended_purchase_price",
            sa.Numeric(12, 2),
            nullable=True,
        ),
    )

    op.add_column(
        "deal_analyses",
        sa.Column(
            "meets_target_roi",
            sa.Boolean(),
            nullable=True,
        ),
    )

    op.add_column(
        "deal_analyses",
        sa.Column(
            "recommendation",
            sa.String(30),
            nullable=True,
        ),
    )

    # 2. Backfill existing records using the current business rules.
    connection = op.get_bind()

    deal_analyses = sa.table(
        "deal_analyses",
        sa.column("id", sa.Integer),
        sa.column("purchase_price", sa.Numeric(12, 2)),
        sa.column("estimated_market_price", sa.Numeric(12, 2)),
        sa.column("additional_costs", sa.Numeric(12, 2)),
        sa.column("roi", sa.Numeric(10, 2)),
    )

    rows = connection.execute(
        sa.select(
            deal_analyses.c.id,
            deal_analyses.c.purchase_price,
            deal_analyses.c.estimated_market_price,
            deal_analyses.c.additional_costs,
            deal_analyses.c.roi,
        )
    ).mappings().all()

    for row in rows:
        purchase_price = float(row["purchase_price"])
        market_price = float(row["estimated_market_price"])
        additional_costs = float(row["additional_costs"])
        roi = float(row["roi"])

        available_amount = market_price - additional_costs

        profit_limit = available_amount - 50.0
        roi_limit = available_amount / 1.20

        maximum_price = round(
            max(0, min(profit_limit, roi_limit)),
            2,
        )

        meets_target_roi = roi >= 20.0

        if purchase_price <= maximum_price * 0.80:
            recommendation = "excellent_deal"
        elif purchase_price <= maximum_price:
            recommendation = "good_deal"
        elif purchase_price <= maximum_price * 1.10:
            recommendation = "fair_deal"
        else:
            recommendation = "overpriced"

        connection.execute(
            sa.text(
                """
                UPDATE deal_analyses
                SET
                    maximum_recommended_purchase_price = :maximum_price,
                    meets_target_roi = :meets_target_roi,
                    recommendation = :recommendation
                WHERE id = :analysis_id
                """
            ),
            {
                "maximum_price": maximum_price,
                "meets_target_roi": meets_target_roi,
                "recommendation": recommendation,
                "analysis_id": row["id"],
            },
        )

    # 3. Enforce NOT NULL after backfilling existing records.
    with op.batch_alter_table("deal_analyses") as batch_op:
        batch_op.alter_column(
            "maximum_recommended_purchase_price",
            existing_type=sa.Numeric(12, 2),
            nullable=False,
        )

        batch_op.alter_column(
            "meets_target_roi",
            existing_type=sa.Boolean(),
            nullable=False,
        )

        batch_op.alter_column(
            "recommendation",
            existing_type=sa.String(30),
            nullable=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("deal_analyses") as batch_op:
        batch_op.drop_column("recommendation")
        batch_op.drop_column("meets_target_roi")
        batch_op.drop_column(
            "maximum_recommended_purchase_price"
        )
