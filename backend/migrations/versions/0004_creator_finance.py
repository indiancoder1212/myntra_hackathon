"""Add configurable creator revenue share and payout allocation.

Revision ID: 0004_creator_finance
Revises: 0003_phase2_domain
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0004_creator_finance"
down_revision = "0003_phase2_domain"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "creator_revenue_share_rules",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("share_percent", sa.Numeric(5, 2), nullable=False),
        sa.Column("currency", sa.String(3), server_default="INR", nullable=False),
        sa.Column("effective_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("effective_until", sa.DateTime(timezone=True)),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("share_percent > 0 AND share_percent <= 100", name="ck_creator_revenue_share_rules_valid_share_percent"),
    )
    op.create_index(
        "ix_creator_revenue_share_rules_active_dates",
        "creator_revenue_share_rules",
        ["is_active", "effective_from", "effective_until"],
    )
    op.create_table(
        "creator_payout_items",
        sa.Column("payout_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("creator_payouts.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("ledger_entry_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("creator_ledger_entries.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_creator_payout_items_positive_payout_item"),
    )


def downgrade() -> None:
    op.drop_table("creator_payout_items")
    op.drop_index("ix_creator_revenue_share_rules_active_dates", table_name="creator_revenue_share_rules")
    op.drop_table("creator_revenue_share_rules")
