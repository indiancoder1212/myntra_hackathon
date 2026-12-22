"""Create Phase 2 commerce, creator and community schema.

Revision ID: 0003_phase2_domain
Revises: 0002_identity
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003_phase2_domain"
down_revision = "0002_identity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table("seller_accounts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("business_name", sa.String(160), nullable=False),
        sa.Column("seller_type", sa.String(20), nullable=False, server_default="external"),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("seller_type IN ('platform','external')", name="ck_seller_accounts_seller_type"),
        sa.CheckConstraint("status IN ('pending','active','suspended')", name="ck_seller_accounts_seller_status"))
    op.create_table("categories",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("parent_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("categories.id", ondelete="SET NULL")),
        sa.Column("name", sa.String(80), nullable=False), sa.Column("slug", sa.String(100), nullable=False, unique=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("products",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("category_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("categories.id", ondelete="SET NULL")),
        sa.Column("seller_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("seller_accounts.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("name", sa.String(180), nullable=False), sa.Column("slug", sa.String(200), nullable=False, unique=True),
        sa.Column("description", sa.Text()), sa.Column("brand", sa.String(100)), sa.Column("gender_target", sa.String(30)),
        sa.Column("occasion_tags", postgresql.JSONB(), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_products_category_active", "products", ["category_id", "is_active"])
    op.create_index("ix_products_seller", "products", ["seller_id"])
    op.create_table("product_variants",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("products.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("sku", sa.String(80), nullable=False, unique=True), sa.Column("size", sa.String(30)),
        sa.Column("color", sa.String(40)), sa.Column("price", sa.Numeric(12,2), nullable=False),
        sa.Column("currency", sa.String(3), server_default="INR", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("price >= 0", name="ck_product_variants_nonnegative_price"))
    op.create_index("ix_variants_product_active", "product_variants", ["product_id", "is_active"])
    op.create_table("inventory_locations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("seller_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("seller_accounts.id", ondelete="RESTRICT")),
        sa.Column("code", sa.String(40), nullable=False, unique=True), sa.Column("name", sa.String(120), nullable=False),
        sa.Column("owner_type", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("owner_type IN ('platform','seller')", name="ck_inventory_locations_owner_type"),
        sa.CheckConstraint("(owner_type = 'platform' AND seller_id IS NULL) OR (owner_type = 'seller' AND seller_id IS NOT NULL)", name="ck_inventory_locations_owner_matches_seller"))
    op.create_table("inventory_stock",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("variant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("product_variants.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("location_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("inventory_locations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("quantity_available", sa.Integer(), server_default="0", nullable=False),
        sa.Column("quantity_reserved", sa.Integer(), server_default="0", nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("variant_id", "location_id"),
        sa.CheckConstraint("quantity_available >= 0 AND quantity_reserved >= 0", name="ck_inventory_stock_nonnegative_quantities"))
    op.create_index("ix_inventory_location", "inventory_stock", ["location_id"])
    op.create_table("product_images",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=False),
        sa.Column("image_url", sa.Text(), nullable=False), sa.Column("alt_text", sa.String(200)),
        sa.Column("sort_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("is_primary", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_product_images_product", "product_images", ["product_id"])
    op.create_index("uq_product_primary_image", "product_images", ["product_id"], unique=True, postgresql_where=sa.text("is_primary"))
    op.create_table("carts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(20), server_default="active", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status IN ('active','converted','abandoned')", name="ck_carts_cart_status"))
    op.create_index("ix_carts_user_status", "carts", ["user_id", "status"])
    op.create_index("uq_carts_one_active_per_user", "carts", ["user_id"], unique=True, postgresql_where=sa.text("status = 'active'"))
    op.create_table("cart_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("cart_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("carts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("variant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("product_variants.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("cart_id", "variant_id"),
        sa.CheckConstraint("quantity > 0", name="ck_cart_items_positive_quantity"))
    op.create_table("wishlists",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(80), server_default="My wishlist", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("wishlist_items",
        sa.Column("wishlist_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("wishlists.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("products.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("orders",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("order_number", sa.String(32), nullable=False, unique=True),
        sa.Column("status", sa.String(24), server_default="pending", nullable=False),
        sa.Column("subtotal", sa.Numeric(12,2), nullable=False), sa.Column("discount_total", sa.Numeric(12,2), server_default="0", nullable=False),
        sa.Column("shipping_total", sa.Numeric(12,2), server_default="0", nullable=False), sa.Column("tax_total", sa.Numeric(12,2), server_default="0", nullable=False),
        sa.Column("grand_total", sa.Numeric(12,2), nullable=False), sa.Column("currency", sa.String(3), server_default="INR", nullable=False),
        sa.Column("recipient_name", sa.String(120), nullable=False), sa.Column("phone_number", sa.String(24), nullable=False),
        sa.Column("address_line1", sa.String(240), nullable=False), sa.Column("address_line2", sa.String(240)),
        sa.Column("city", sa.String(100), nullable=False), sa.Column("state", sa.String(100), nullable=False),
        sa.Column("postal_code", sa.String(16), nullable=False), sa.Column("country_code", sa.String(2), server_default="IN", nullable=False),
        sa.Column("placed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status IN ('pending','confirmed','processing','shipped','delivered','cancelled','refunded')", name="ck_orders_order_status"),
        sa.CheckConstraint("subtotal >= 0 AND discount_total >= 0 AND shipping_total >= 0 AND tax_total >= 0 AND grand_total >= 0", name="ck_orders_nonnegative_totals"))
    op.create_index("ix_orders_user_created", "orders", ["user_id", "created_at"])
    op.create_table("order_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("orders.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("variant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("product_variants.id", ondelete="SET NULL")),
        sa.Column("seller_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("seller_accounts.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("product_name", sa.String(180), nullable=False), sa.Column("sku", sa.String(80), nullable=False),
        sa.Column("selected_size", sa.String(30)), sa.Column("selected_color", sa.String(40)),
        sa.Column("unit_price", sa.Numeric(12,2), nullable=False), sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("line_total", sa.Numeric(12,2), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("unit_price >= 0 AND quantity > 0 AND line_total >= 0", name="ck_order_items_valid_line_amounts"))
    op.create_index("ix_order_items_order", "order_items", ["order_id"])
    op.create_table("payment_intents",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("purpose", sa.String(24), nullable=False), sa.Column("reference_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("provider", sa.String(24), server_default="razorpay", nullable=False),
        sa.Column("provider_order_id", sa.String(120)), sa.Column("provider_payment_id", sa.String(120)),
        sa.Column("status", sa.String(20), server_default="created", nullable=False),
        sa.Column("amount", sa.Numeric(12,2), nullable=False), sa.Column("currency", sa.String(3), server_default="INR", nullable=False),
        sa.Column("idempotency_key", sa.String(100), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("purpose IN ('order','subscription','outfit_purchase')", name="ck_payment_intents_payment_purpose"),
        sa.CheckConstraint("status IN ('created','pending','succeeded','failed','cancelled')", name="ck_payment_intents_payment_status"),
        sa.CheckConstraint("amount > 0", name="ck_payment_intents_positive_amount"),
        ))
    op.create_index("uq_payment_intents_provider_order_id", "payment_intents", ["provider", "provider_order_id"], unique=True)
    op.create_index("uq_payment_intents_provider_payment_id", "payment_intents", ["provider", "provider_payment_id"], unique=True)
    op.create_index("ix_payment_reference", "payment_intents", ["purpose", "reference_id"])
    op.create_table("payment_transactions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("payment_intent_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("payment_intents.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("provider_event_type", sa.String(80), nullable=False), sa.Column("provider_reference", sa.String(120)),
        sa.Column("status", sa.String(20), nullable=False), sa.Column("amount", sa.Numeric(12,2)),
        sa.Column("payload", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_payment_transactions_intent", "payment_transactions", ["payment_intent_id", "created_at"])
    op.create_table("payment_webhook_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("provider", sa.String(24), nullable=False), sa.Column("provider_event_id", sa.String(160), nullable=False),
        sa.Column("event_type", sa.String(100), nullable=False), sa.Column("signature_verified", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("provider", "provider_event_id"))
    op.create_index("ix_webhook_unprocessed", "payment_webhook_events", ["processed_at"])
    op.create_table("refunds",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("payment_intent_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("payment_intents.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("provider_refund_id", sa.String(120), unique=True), sa.Column("amount", sa.Numeric(12,2), nullable=False),
        sa.Column("currency", sa.String(3), server_default="INR", nullable=False), sa.Column("status", sa.String(20), server_default="pending", nullable=False),
        sa.Column("reason", sa.String(300)), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_refunds_positive_refund"),
        sa.CheckConstraint("status IN ('pending','processed','failed')", name="ck_refunds_refund_status"))
    op.create_table("outfits",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("creator_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="RESTRICT")),
        sa.Column("title", sa.String(120), nullable=False), sa.Column("description", sa.String(600)),
        sa.Column("visibility", sa.String(20), server_default="private", nullable=False),
        sa.Column("access_tier", sa.String(20), server_default="free", nullable=False),
        sa.Column("source", sa.String(20), nullable=False), sa.Column("status", sa.String(20), server_default="draft", nullable=False),
        sa.Column("price", sa.Numeric(12,2)), sa.Column("currency", sa.String(3), server_default="INR", nullable=False),
        sa.Column("cover_image_url", sa.Text()), sa.Column("published_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("visibility IN ('private','unlisted','public')", name="ck_outfits_outfit_visibility"),
        sa.CheckConstraint("access_tier IN ('free','premium','purchase')", name="ck_outfits_outfit_access"),
        sa.CheckConstraint("source IN ('platform','user')", name="ck_outfits_outfit_source"),
        sa.CheckConstraint("status IN ('draft','published','archived')", name="ck_outfits_outfit_status"),
        sa.CheckConstraint("(source = 'platform' AND creator_user_id IS NULL) OR (source = 'user' AND creator_user_id IS NOT NULL)", name="ck_outfits_outfit_creator_source"),
        sa.CheckConstraint("price IS NULL OR price >= 0", name="ck_outfits_outfit_price"))
    op.create_table("outfit_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("outfit_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("outfits.id", ondelete="CASCADE"), nullable=False),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("products.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("variant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("product_variants.id", ondelete="SET NULL")),
        sa.Column("slot", sa.String(24), nullable=False), sa.Column("sort_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("slot IN ('top','bottom','footwear','accessory','outerwear','other')", name="ck_outfit_items_outfit_slot"))
    op.create_index("ix_outfit_items_outfit", "outfit_items", ["outfit_id"])
    op.create_table("outfit_purchases",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("outfit_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("outfits.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("buyer_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("payment_intent_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("payment_intents.id", ondelete="RESTRICT"), unique=True),
        sa.Column("amount", sa.Numeric(12,2), nullable=False), sa.Column("currency", sa.String(3), server_default="INR", nullable=False),
        sa.Column("status", sa.String(20), server_default="pending", nullable=False), sa.Column("purchased_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("outfit_id", "buyer_user_id"),
        sa.CheckConstraint("amount >= 0", name="ck_outfit_purchases_purchase_amount"),
        sa.CheckConstraint("status IN ('pending','completed','refunded','cancelled')", name="ck_outfit_purchases_purchase_status"))
    op.create_table("creator_profiles",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("handle", sa.String(40), nullable=False, unique=True), sa.Column("bio", sa.String(500)),
        sa.Column("status", sa.String(20), server_default="pending", nullable=False), sa.Column("payout_provider_ref", sa.String(120)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status IN ('pending','active','suspended')", name="ck_creator_profiles_creator_status"))
    op.create_table("creator_ledger_entries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("creator_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("creator_profiles.user_id", ondelete="RESTRICT"), nullable=False),
        sa.Column("outfit_purchase_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("outfit_purchases.id", ondelete="RESTRICT"), unique=True),
        sa.Column("entry_type", sa.String(20), server_default="purchase", nullable=False), sa.Column("direction", sa.String(10), server_default="credit", nullable=False),
        sa.Column("amount", sa.Numeric(12,2), nullable=False), sa.Column("currency", sa.String(3), server_default="INR", nullable=False),
        sa.Column("status", sa.String(20), server_default="pending", nullable=False), sa.Column("idempotency_key", sa.String(120), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("entry_type IN ('purchase','adjustment','payout')", name="ck_creator_ledger_entries_ledger_type"),
        sa.CheckConstraint("direction IN ('credit','debit')", name="ck_creator_ledger_entries_ledger_direction"),
        sa.CheckConstraint("amount >= 0", name="ck_creator_ledger_entries_ledger_amount"),
        sa.CheckConstraint("status IN ('pending','available','reversed','paid')", name="ck_creator_ledger_entries_ledger_status"))
    op.create_table("creator_payouts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("creator_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("creator_profiles.user_id", ondelete="RESTRICT"), nullable=False),
        sa.Column("provider", sa.String(30), nullable=False), sa.Column("provider_payout_id", sa.String(120), unique=True),
        sa.Column("amount", sa.Numeric(12,2), nullable=False), sa.Column("currency", sa.String(3), server_default="INR", nullable=False),
        sa.Column("status", sa.String(20), server_default="pending", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_creator_payouts_payout_amount"),
        sa.CheckConstraint("status IN ('pending','processing','paid','failed')", name="ck_creator_payouts_payout_status"))
    op.create_table("subscription_plans",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True), sa.Column("code", sa.String(40), nullable=False, unique=True),
        sa.Column("name", sa.String(80), nullable=False), sa.Column("price", sa.Numeric(12,2), nullable=False),
        sa.Column("currency", sa.String(3), server_default="INR", nullable=False), sa.Column("billing_interval", sa.String(12), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("price >= 0", name="ck_subscription_plans_plan_price"),
        sa.CheckConstraint("billing_interval IN ('month','year')", name="ck_subscription_plans_plan_interval"))
    op.create_table("subscriptions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("plan_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("subscription_plans.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("provider", sa.String(24), server_default="razorpay", nullable=False), sa.Column("provider_subscription_id", sa.String(120), unique=True),
        sa.Column("status", sa.String(20), server_default="created", nullable=False), sa.Column("current_period_start", sa.DateTime(timezone=True)),
        sa.Column("current_period_end", sa.DateTime(timezone=True)), sa.Column("cancelled_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status IN ('created','trialing','active','past_due','cancelled','expired')", name="ck_subscriptions_subscription_status"))
    op.create_index("ix_subscriptions_user_status", "subscriptions", ["user_id", "status"])
    op.create_table("subscription_entitlements",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("subscription_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("subscriptions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("code", sa.String(60), nullable=False), sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True)), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("subscription_id", "code", "starts_at"))
    op.create_index("ix_entitlements_code_end", "subscription_entitlements", ["code", "ends_at"])
    op.create_table("posts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("author_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("outfit_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("outfits.id", ondelete="SET NULL")),
        sa.Column("caption", sa.String(2000)), sa.Column("status", sa.String(20), server_default="draft", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('draft','published','hidden','removed')", name="ck_posts_post_status"))
    op.create_index("ix_posts_author_created", "posts", ["author_user_id", "created_at"])
    op.create_table("post_media",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("post_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("media_url", sa.Text(), nullable=False), sa.Column("media_type", sa.String(12), nullable=False),
        sa.Column("sort_order", sa.Integer(), server_default="0", nullable=False), sa.Column("alt_text", sa.String(200)),
        sa.CheckConstraint("media_type IN ('image','video')", name="ck_post_media_media_type"))
    op.create_table("post_comments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("post_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("author_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("parent_comment_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("post_comments.id", ondelete="SET NULL")),
        sa.Column("body", sa.String(1200), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_post_comments_post_created", "post_comments", ["post_id", "created_at"])
    for table_name in ("post_likes", "post_saves"):
        op.create_table(table_name,
            sa.Column("post_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("posts.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("user_follows",
        sa.Column("follower_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("followed_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("follower_user_id <> followed_user_id", name="ck_user_follows_no_self_follow"))
    op.create_table("fit_profiles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("label", sa.String(60), nullable=False), sa.Column("height_cm", sa.Numeric(5,2)),
        sa.Column("usual_size", sa.String(30)), sa.Column("fit_preference", sa.String(20)),
        sa.Column("measurements", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_fit_profiles_user", "fit_profiles", ["user_id"])
    op.create_table("fit_recommendations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("fit_profile_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("fit_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("products.id", ondelete="SET NULL")),
        sa.Column("variant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("product_variants.id", ondelete="SET NULL")),
        sa.Column("recommendation", postgresql.JSONB(), nullable=False), sa.Column("model_version", sa.String(80)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("notifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("notification_type", sa.String(40), nullable=False),
        sa.Column("payload", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index("ix_notifications_user_created", "notifications", ["user_id", "created_at"])


def downgrade() -> None:
    for name in (
        "notifications", "fit_recommendations", "fit_profiles", "user_follows",
        "post_saves", "post_likes", "post_comments", "post_media", "posts",
        "subscription_entitlements", "subscriptions", "subscription_plans",
        "creator_payouts", "creator_ledger_entries", "creator_profiles",
        "outfit_purchases", "outfit_items", "outfits", "refunds",
        "payment_webhook_events", "payment_transactions", "payment_intents",
        "order_items", "orders", "wishlist_items", "wishlists", "cart_items", "carts",
        "product_images", "inventory_stock", "inventory_locations", "product_variants",
        "products", "categories", "seller_accounts",
    ):
        op.drop_table(name)
