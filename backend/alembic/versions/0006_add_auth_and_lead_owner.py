from __future__ import annotations

import sqlalchemy as sa
from alembic import op


revision = "0006_add_auth_and_lead_owner"
down_revision = "0005_add_lead_owner_name"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("username", sa.String(length=50), nullable=True))
    op.add_column("users", sa.Column("password_hash", sa.String(length=255), nullable=False, server_default=""))
    op.add_column("users", sa.Column("role", sa.String(length=20), nullable=False, server_default="user"))
    op.add_column("users", sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("users", sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True))

    op.execute(
        """
        UPDATE users
        SET username = substring(
            coalesce(nullif(split_part(email, '@', 1), ''), 'user')
            || '_'
            || substring(replace(id::text, '-', '') from 1 for 8)
            from 1 for 50
        )
        WHERE username IS NULL
        """
    )
    op.alter_column("users", "username", existing_type=sa.String(length=50), nullable=False)
    op.create_index("ix_users_username", "users", ["username"], unique=True)

    op.create_table(
        "user_sessions",
        sa.Column("id", sa.dialects.postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("user_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("token_hash", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_user_sessions_user_id", "user_sessions", ["user_id"], unique=False)
    op.create_index("ix_user_sessions_token_hash", "user_sessions", ["token_hash"], unique=True)

    op.add_column("leads", sa.Column("owner_id", sa.dialects.postgresql.UUID(as_uuid=True), nullable=True, comment="负责人用户ID"))
    op.create_foreign_key("fk_leads_owner_id_users", "leads", "users", ["owner_id"], ["id"], ondelete="SET NULL")
    op.create_index("ix_leads_owner_id", "leads", ["owner_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_leads_owner_id", table_name="leads")
    op.drop_constraint("fk_leads_owner_id_users", "leads", type_="foreignkey")
    op.drop_column("leads", "owner_id")

    op.drop_index("ix_user_sessions_token_hash", table_name="user_sessions")
    op.drop_index("ix_user_sessions_user_id", table_name="user_sessions")
    op.drop_table("user_sessions")

    op.drop_index("ix_users_username", table_name="users")
    op.drop_column("users", "last_login_at")
    op.drop_column("users", "is_active")
    op.drop_column("users", "role")
    op.drop_column("users", "password_hash")
    op.drop_column("users", "username")
