from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "0005_add_lead_owner_name"
down_revision = "0004_add_lead_automation_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "leads",
        sa.Column(
            "owner_name",
            sa.String(length=255),
            nullable=False,
            server_default="",
            comment="负责人",
        ),
    )


def downgrade() -> None:
    op.drop_column("leads", "owner_name")
