from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "0003_create_crm_entities"
down_revision = "0002_create_companies"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "contacts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False, comment="主键"),
        sa.Column("name", sa.String(length=255), nullable=False, comment="联系人姓名"),
        sa.Column("email", sa.String(length=320), nullable=False, server_default="", comment="邮箱"),
        sa.Column("phone", sa.String(length=50), nullable=False, server_default="", comment="手机号"),
        sa.Column("position", sa.String(length=100), nullable=False, server_default="", comment="职位"),
        sa.Column("company_id", sa.Integer(), nullable=True, comment="所属公司ID"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()"), comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()"), comment="更新时间"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="SET NULL"),
    )

    op.create_table(
        "leads",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False, comment="主键"),
        sa.Column("name", sa.String(length=255), nullable=False, comment="线索名称"),
        sa.Column("email", sa.String(length=320), nullable=False, server_default="", comment="邮箱"),
        sa.Column("phone", sa.String(length=50), nullable=False, server_default="", comment="手机号"),
        sa.Column("source", sa.String(length=100), nullable=False, server_default="", comment="线索来源"),
        sa.Column("status", sa.String(length=100), nullable=False, server_default="", comment="线索状态"),
        sa.Column("score", sa.Integer(), nullable=False, server_default="0", comment="线索评分"),
        sa.Column("company_id", sa.Integer(), nullable=True, comment="关联公司ID"),
        sa.Column("contact_id", sa.Integer(), nullable=True, comment="关联联系人ID"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()"), comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()"), comment="更新时间"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["contact_id"], ["contacts.id"], ondelete="SET NULL"),
    )

    op.create_table(
        "opportunities",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False, comment="主键"),
        sa.Column("name", sa.String(length=255), nullable=False, comment="商机名称"),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False, server_default="0.00", comment="商机金额"),
        sa.Column("stage", sa.String(length=100), nullable=False, server_default="", comment="商机阶段"),
        sa.Column("probability", sa.Integer(), nullable=False, server_default="0", comment="成交概率"),
        sa.Column("close_date", sa.Date(), nullable=True, comment="预计成交日期"),
        sa.Column("lead_id", sa.Integer(), nullable=True, comment="关联线索ID"),
        sa.Column("company_id", sa.Integer(), nullable=True, comment="关联公司ID"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()"), comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()"), comment="更新时间"),
        sa.ForeignKeyConstraint(["lead_id"], ["leads.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="SET NULL"),
    )

    op.create_table(
        "activities",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True, nullable=False, comment="主键"),
        sa.Column("type", sa.String(length=100), nullable=False, comment="活动类型"),
        sa.Column("description", sa.Text(), nullable=False, server_default="", comment="活动描述"),
        sa.Column("date", sa.DateTime(timezone=True), nullable=False, comment="活动时间"),
        sa.Column("lead_id", sa.Integer(), nullable=True, comment="关联线索ID"),
        sa.Column("opportunity_id", sa.Integer(), nullable=True, comment="关联商机ID"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()"), comment="创建时间"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()"), comment="更新时间"),
        sa.ForeignKeyConstraint(["lead_id"], ["leads.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["opportunity_id"], ["opportunities.id"], ondelete="SET NULL"),
    )


def downgrade() -> None:
    op.drop_table("activities")
    op.drop_table("opportunities")
    op.drop_table("leads")
    op.drop_table("contacts")
