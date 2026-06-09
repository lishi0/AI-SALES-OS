from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "0009_add_lead_sales_closure_fields"
down_revision = "0008_add_industry_sales_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "leads",
        sa.Column("follow_stage", sa.String(length=100), nullable=False, server_default="", comment="跟进阶段"),
    )
    op.add_column(
        "leads",
        sa.Column("competitor_brand", sa.String(length=255), nullable=False, server_default="", comment="竞品品牌"),
    )
    op.add_column(
        "leads",
        sa.Column("expected_close_date", sa.String(length=50), nullable=False, server_default="", comment="预计成交时间"),
    )
    op.add_column(
        "leads",
        sa.Column("sample_records", sa.JSON(), nullable=False, server_default=sa.text("'[]'::json"), comment="打样记录"),
    )
    op.add_column(
        "leads",
        sa.Column("quote_records", sa.JSON(), nullable=False, server_default=sa.text("'[]'::json"), comment="报价记录"),
    )


def downgrade() -> None:
    op.drop_column("leads", "quote_records")
    op.drop_column("leads", "sample_records")
    op.drop_column("leads", "expected_close_date")
    op.drop_column("leads", "competitor_brand")
    op.drop_column("leads", "follow_stage")
