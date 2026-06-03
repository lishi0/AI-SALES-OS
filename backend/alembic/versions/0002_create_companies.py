from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "0002_create_companies"
down_revision = "0001_init"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "companies",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False, comment="主键"),
        sa.Column("name", sa.String(length=255), nullable=False, comment="公司名称"),
        sa.Column("industry", sa.String(length=100), nullable=False, server_default="", comment="行业"),
        sa.Column("size", sa.String(length=100), nullable=False, server_default="", comment="公司规模"),
        sa.Column("website", sa.String(length=255), nullable=False, server_default="", comment="官网"),
        sa.Column("address", sa.String(length=255), nullable=False, server_default="", comment="地址"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()"), comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()"), comment="更新时间"),
    )


def downgrade() -> None:
    op.drop_table("companies")
