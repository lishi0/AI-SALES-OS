from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "0004_add_lead_automation_fields"
down_revision = "0003_create_crm_entities"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "leads",
        sa.Column(
            "need_analysis_summary",
            sa.String(length=1000),
            nullable=False,
            server_default="",
            comment="需求分析摘要",
        ),
    )
    op.add_column(
        "leads",
        sa.Column(
            "need_analysis_result",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'{}'::json"),
            comment="需求分析结果",
        ),
    )


def downgrade() -> None:
    op.drop_column("leads", "need_analysis_result")
    op.drop_column("leads", "need_analysis_summary")
