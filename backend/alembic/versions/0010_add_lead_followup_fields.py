from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "0010_add_lead_followup_fields"
down_revision = "0009_add_lead_sales_closure_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "leads",
        sa.Column("deal_probability", sa.Integer(), nullable=False, server_default="0", comment="成交概率"),
    )
    op.add_column(
        "leads",
        sa.Column("expected_order_amount", sa.Integer(), nullable=False, server_default="0", comment="预计订单金额"),
    )
    op.add_column(
        "leads",
        sa.Column("next_action", sa.String(length=255), nullable=False, server_default="", comment="下一步动作"),
    )
    op.add_column(
        "leads",
        sa.Column("next_follow_up_at", sa.String(length=50), nullable=False, server_default="", comment="下次跟进时间"),
    )


def downgrade() -> None:
    op.drop_column("leads", "next_follow_up_at")
    op.drop_column("leads", "next_action")
    op.drop_column("leads", "expected_order_amount")
    op.drop_column("leads", "deal_probability")
