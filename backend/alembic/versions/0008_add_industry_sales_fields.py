from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "0008_add_industry_sales_fields"
down_revision = "0007_add_company_research_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "companies",
        sa.Column("customer_type", sa.String(length=100), nullable=False, server_default="", comment="客户类型"),
    )
    op.add_column(
        "companies",
        sa.Column("application_scenario", sa.String(length=255), nullable=False, server_default="", comment="应用场景"),
    )
    op.add_column(
        "companies",
        sa.Column("target_market", sa.String(length=100), nullable=False, server_default="", comment="目标市场"),
    )
    op.add_column(
        "companies",
        sa.Column("equipment_interest", sa.String(length=255), nullable=False, server_default="", comment="关注设备类型"),
    )
    op.add_column(
        "companies",
        sa.Column("consumables_interest", sa.String(length=255), nullable=False, server_default="", comment="关注耗材类型"),
    )

    op.add_column(
        "contacts",
        sa.Column("decision_role", sa.String(length=100), nullable=False, server_default="", comment="决策角色"),
    )
    op.add_column(
        "contacts",
        sa.Column("responsibility_area", sa.String(length=100), nullable=False, server_default="", comment="负责领域"),
    )
    op.add_column(
        "contacts",
        sa.Column("preferred_language", sa.String(length=50), nullable=False, server_default="", comment="偏好语言"),
    )

    op.add_column(
        "leads",
        sa.Column("customer_type", sa.String(length=100), nullable=False, server_default="", comment="客户类型"),
    )
    op.add_column(
        "leads",
        sa.Column("application_scenario", sa.String(length=255), nullable=False, server_default="", comment="应用场景"),
    )
    op.add_column(
        "leads",
        sa.Column("interested_equipment", sa.String(length=255), nullable=False, server_default="", comment="意向设备类型"),
    )
    op.add_column(
        "leads",
        sa.Column("interested_consumables", sa.String(length=255), nullable=False, server_default="", comment="意向耗材类型"),
    )
    op.add_column(
        "leads",
        sa.Column("target_market", sa.String(length=100), nullable=False, server_default="", comment="目标市场"),
    )
    op.add_column(
        "leads",
        sa.Column("purchase_cycle", sa.String(length=100), nullable=False, server_default="", comment="预计采购周期"),
    )
    op.add_column(
        "leads",
        sa.Column("sample_required", sa.Boolean(), nullable=False, server_default=sa.false(), comment="是否需要样机打样"),
    )


def downgrade() -> None:
    op.drop_column("leads", "sample_required")
    op.drop_column("leads", "purchase_cycle")
    op.drop_column("leads", "target_market")
    op.drop_column("leads", "interested_consumables")
    op.drop_column("leads", "interested_equipment")
    op.drop_column("leads", "application_scenario")
    op.drop_column("leads", "customer_type")

    op.drop_column("contacts", "preferred_language")
    op.drop_column("contacts", "responsibility_area")
    op.drop_column("contacts", "decision_role")

    op.drop_column("companies", "consumables_interest")
    op.drop_column("companies", "equipment_interest")
    op.drop_column("companies", "target_market")
    op.drop_column("companies", "application_scenario")
    op.drop_column("companies", "customer_type")
