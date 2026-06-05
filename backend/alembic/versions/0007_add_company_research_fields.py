from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "0007_add_company_research_fields"
down_revision = "0006_add_auth_and_lead_owner"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "companies",
        sa.Column(
            "research_summary",
            sa.String(length=1000),
            nullable=False,
            server_default="",
            comment="企业调研摘要",
        ),
    )
    op.add_column(
        "companies",
        sa.Column(
            "research_result",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'{}'::json"),
            comment="企业调研结果",
        ),
    )


def downgrade() -> None:
    op.drop_column("companies", "research_result")
    op.drop_column("companies", "research_summary")
