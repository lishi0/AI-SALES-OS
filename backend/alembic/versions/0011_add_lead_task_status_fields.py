from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "0011_add_lead_task_status_fields"
down_revision = "0010_add_lead_followup_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "leads",
        sa.Column("follow_up_task_status", sa.String(length=50), nullable=False, server_default="open", comment="跟进任务状态"),
    )
    op.add_column(
        "leads",
        sa.Column("last_follow_up_at", sa.String(length=50), nullable=False, server_default="", comment="最近跟进时间"),
    )
    op.add_column(
        "leads",
        sa.Column("last_follow_up_note", sa.String(length=500), nullable=False, server_default="", comment="最近跟进备注"),
    )


def downgrade() -> None:
    op.drop_column("leads", "last_follow_up_note")
    op.drop_column("leads", "last_follow_up_at")
    op.drop_column("leads", "follow_up_task_status")
