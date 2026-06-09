from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "0012_add_lead_task_history"
down_revision = "0011_add_lead_task_status_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "leads",
        sa.Column("task_history", sa.JSON(), nullable=False, server_default=sa.text("'[]'::json"), comment="任务处理历史"),
    )


def downgrade() -> None:
    op.drop_column("leads", "task_history")
