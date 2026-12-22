"""Phase 2 commerce, catalog, creator, community and fit models."""
from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, Numeric,
    String, Text, UniqueConstraint, func, text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import Uuid

from app.db.base import Base


def id_column():
    return mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)


def created_column():
    return mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


def updated_column():
    return mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class SellerAccount(Base):
    __tablename__ = "seller_accounts"
    id: Mapped[uuid.UUID] = id_column()
    owner_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    business_name: Mapped[str] = mapped_column(String(160), nullable=False)
    seller_type: Mapped[str] = mapped_column(String(20), nullable=False, server_default="external")
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="pending")
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = updated_column()
    __table_args__ = (CheckConstraint("seller_type IN ('platform', 'external')", name="seller_type"), CheckConstraint("status IN ('pending', 'active', 'suspended')", name="seller_status"))


class Category(Base):
    __tablename__ = "categories"
    id: Mapped[uuid.UUID] = id_column()
    parent_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("categories.id", ondelete="SET NULL"))
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = updated_column()


class Product(Base):
    __tablename__ = "products"
    id: Mapped[uuid.UUID] = id_column()
    category_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("categories.id", ondelete="SET NULL"))
    seller_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("seller_accounts.id", ondelete="RESTRICT"), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    slug: Mapped[str] = mapped_column(String(200), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(Text)
    brand: Mapped[str | None] = mapped_column(String(100))
    gender_target: Mapped[str | None] = mapped_column(String(30))
    occasion_tags: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default="[]")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = updated_column()
    __table_args__ = (Index("ix_products_category_active", "category_id", "is_active"), Index("ix_products_seller", "seller_id"))


class ProductVariant(Base):
    __tablename__ = "product_variants"
    id: Mapped[uuid.UUID] = id_column()
    product_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("products.id", ondelete="RESTRICT"), nullable=False)
    sku: Mapped[str] = mapped_column(String(80), nullable=False, unique=True)
    size: Mapped[str | None] = mapped_column(String(30))
    color: Mapped[str | None] = mapped_column(String(40))
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, server_default="INR")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = updated_column()
    __table_args__ = (CheckConstraint("price >= 0", name="nonnegative_price"), Index("ix_variants_product_active", "product_id", "is_active"))


class InventoryLocation(Base):
    __tablename__ = "inventory_locations"
    id: Mapped[uuid.UUID] = id_column()
    seller_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("seller_accounts.id", ondelete="RESTRICT"))
    code: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    owner_type: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = created_column()
    __table_args__ = (CheckConstraint("owner_type IN ('platform', 'seller')", name="owner_type"), CheckConstraint("(owner_type = 'platform' AND seller_id IS NULL) OR (owner_type = 'seller' AND seller_id IS NOT NULL)", name="owner_matches_seller"))


class InventoryStock(Base):
    __tablename__ = "inventory_stock"
    id: Mapped[uuid.UUID] = id_column()
    variant_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("product_variants.id", ondelete="RESTRICT"), nullable=False)
    location_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("inventory_locations.id", ondelete="RESTRICT"), nullable=False)
    quantity_available: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    quantity_reserved: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    updated_at: Mapped[datetime] = updated_column()
    __table_args__ = (UniqueConstraint("variant_id", "location_id"), CheckConstraint("quantity_available >= 0 AND quantity_reserved >= 0", name="nonnegative_quantities"), Index("ix_inventory_location", "location_id"))


class ProductImage(Base):
    __tablename__ = "product_images"
    id: Mapped[uuid.UUID] = id_column()
    product_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    image_url: Mapped[str] = mapped_column(Text, nullable=False)
    alt_text: Mapped[str | None] = mapped_column(String(200))
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    created_at: Mapped[datetime] = created_column()
    __table_args__ = (Index("ix_product_images_product", "product_id"), Index("uq_product_primary_image", "product_id", unique=True, postgresql_where=text("is_primary")),)


class Cart(Base):
    __tablename__ = "carts"
    id: Mapped[uuid.UUID] = id_column()
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="active")
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = updated_column()
    __table_args__ = (CheckConstraint("status IN ('active', 'converted', 'abandoned')", name="cart_status"), Index("ix_carts_user_status", "user_id", "status"), Index("uq_carts_one_active_per_user", "user_id", unique=True, postgresql_where=text("status = 'active'")))


class CartItem(Base):
    __tablename__ = "cart_items"
    id: Mapped[uuid.UUID] = id_column()
    cart_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("carts.id", ondelete="CASCADE"), nullable=False)
    variant_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("product_variants.id", ondelete="RESTRICT"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = updated_column()
    __table_args__ = (UniqueConstraint("cart_id", "variant_id"), CheckConstraint("quantity > 0", name="positive_quantity"))


class Wishlist(Base):
    __tablename__ = "wishlists"
    id: Mapped[uuid.UUID] = id_column()
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(80), nullable=False, server_default="My wishlist")
    created_at: Mapped[datetime] = created_column()


class WishlistItem(Base):
    __tablename__ = "wishlist_items"
    wishlist_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("wishlists.id", ondelete="CASCADE"), primary_key=True)
    product_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("products.id", ondelete="CASCADE"), primary_key=True)
    created_at: Mapped[datetime] = created_column()


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[uuid.UUID] = id_column()
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    order_number: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, server_default="pending")
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    discount_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, server_default="0")
    shipping_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, server_default="0")
    tax_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, server_default="0")
    grand_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, server_default="INR")
    recipient_name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone_number: Mapped[str] = mapped_column(String(24), nullable=False)
    address_line1: Mapped[str] = mapped_column(String(240), nullable=False)
    address_line2: Mapped[str | None] = mapped_column(String(240))
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    postal_code: Mapped[str] = mapped_column(String(16), nullable=False)
    country_code: Mapped[str] = mapped_column(String(2), nullable=False, server_default="IN")
    placed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = updated_column()
    __table_args__ = (CheckConstraint("status IN ('pending','confirmed','processing','shipped','delivered','cancelled','refunded')", name="order_status"), CheckConstraint("subtotal >= 0 AND discount_total >= 0 AND shipping_total >= 0 AND tax_total >= 0 AND grand_total >= 0", name="nonnegative_totals"), Index("ix_orders_user_created", "user_id", "created_at"))


class OrderItem(Base):
    __tablename__ = "order_items"
    id: Mapped[uuid.UUID] = id_column()
    order_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("orders.id", ondelete="RESTRICT"), nullable=False)
    variant_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("product_variants.id", ondelete="SET NULL"))
    seller_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("seller_accounts.id", ondelete="RESTRICT"), nullable=False)
    product_name: Mapped[str] = mapped_column(String(180), nullable=False)
    sku: Mapped[str] = mapped_column(String(80), nullable=False)
    selected_size: Mapped[str | None] = mapped_column(String(30))
    selected_color: Mapped[str | None] = mapped_column(String(40))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    line_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    created_at: Mapped[datetime] = created_column()
    __table_args__ = (CheckConstraint("unit_price >= 0 AND quantity > 0 AND line_total >= 0", name="valid_line_amounts"), Index("ix_order_items_order", "order_id"))


class PaymentIntent(Base):
    __tablename__ = "payment_intents"
    id: Mapped[uuid.UUID] = id_column()
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    purpose: Mapped[str] = mapped_column(String(24), nullable=False)
    reference_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    provider: Mapped[str] = mapped_column(String(24), nullable=False, server_default="razorpay")
    provider_order_id: Mapped[str | None] = mapped_column(String(120))
    provider_payment_id: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="created")
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, server_default="INR")
    idempotency_key: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = updated_column()
    __table_args__ = (CheckConstraint("purpose IN ('order','subscription','outfit_purchase')", name="payment_purpose"), CheckConstraint("status IN ('created','pending','succeeded','failed','cancelled')", name="payment_status"), CheckConstraint("amount > 0", name="positive_amount"), Index("uq_payment_intents_provider_order_id", "provider", "provider_order_id", unique=True), Index("uq_payment_intents_provider_payment_id", "provider", "provider_payment_id", unique=True), Index("ix_payment_reference", "purpose", "reference_id"))


class PaymentTransaction(Base):
    __tablename__ = "payment_transactions"
    id: Mapped[uuid.UUID] = id_column()
    payment_intent_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("payment_intents.id", ondelete="RESTRICT"), nullable=False)
    provider_event_type: Mapped[str] = mapped_column(String(80), nullable=False)
    provider_reference: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default="{}")
    created_at: Mapped[datetime] = created_column()
    __table_args__ = (Index("ix_payment_transactions_intent", "payment_intent_id", "created_at"),)


class PaymentWebhookEvent(Base):
    __tablename__ = "payment_webhook_events"
    id: Mapped[uuid.UUID] = id_column()
    provider: Mapped[str] = mapped_column(String(24), nullable=False)
    provider_event_id: Mapped[str] = mapped_column(String(160), nullable=False)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    signature_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    received_at: Mapped[datetime] = created_column()
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (UniqueConstraint("provider", "provider_event_id"), Index("ix_webhook_unprocessed", "processed_at"))


class Refund(Base):
    __tablename__ = "refunds"
    id: Mapped[uuid.UUID] = id_column()
    payment_intent_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("payment_intents.id", ondelete="RESTRICT"), nullable=False)
    provider_refund_id: Mapped[str | None] = mapped_column(String(120), unique=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, server_default="INR")
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="pending")
    reason: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = created_column()
    __table_args__ = (CheckConstraint("amount > 0", name="positive_refund"), CheckConstraint("status IN ('pending','processed','failed')", name="refund_status"))


class Outfit(Base):
    __tablename__ = "outfits"
    id: Mapped[uuid.UUID] = id_column()
    creator_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"))
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(600))
    visibility: Mapped[str] = mapped_column(String(20), nullable=False, server_default="private")
    access_tier: Mapped[str] = mapped_column(String(20), nullable=False, server_default="free")
    source: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="draft")
    price: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    currency: Mapped[str] = mapped_column(String(3), nullable=False, server_default="INR")
    cover_image_url: Mapped[str | None] = mapped_column(Text)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = updated_column()
    __table_args__ = (CheckConstraint("visibility IN ('private','unlisted','public')", name="outfit_visibility"), CheckConstraint("access_tier IN ('free','premium','purchase')", name="outfit_access"), CheckConstraint("source IN ('platform','user')", name="outfit_source"), CheckConstraint("status IN ('draft','published','archived')", name="outfit_status"), CheckConstraint("(source = 'platform' AND creator_user_id IS NULL) OR (source = 'user' AND creator_user_id IS NOT NULL)", name="outfit_creator_source"), CheckConstraint("price IS NULL OR price >= 0", name="outfit_price"))


class OutfitItem(Base):
    __tablename__ = "outfit_items"
    id: Mapped[uuid.UUID] = id_column()
    outfit_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("outfits.id", ondelete="CASCADE"), nullable=False)
    product_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("products.id", ondelete="RESTRICT"), nullable=False)
    variant_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("product_variants.id", ondelete="SET NULL"))
    slot: Mapped[str] = mapped_column(String(24), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    created_at: Mapped[datetime] = created_column()
    __table_args__ = (CheckConstraint("slot IN ('top','bottom','footwear','accessory','outerwear','other')", name="outfit_slot"), Index("ix_outfit_items_outfit", "outfit_id"))


class OutfitPurchase(Base):
    __tablename__ = "outfit_purchases"
    id: Mapped[uuid.UUID] = id_column()
    outfit_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("outfits.id", ondelete="RESTRICT"), nullable=False)
    buyer_user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    payment_intent_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("payment_intents.id", ondelete="RESTRICT"), unique=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, server_default="INR")
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="pending")
    purchased_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_column()
    __table_args__ = (UniqueConstraint("outfit_id", "buyer_user_id"), CheckConstraint("amount >= 0", name="purchase_amount"), CheckConstraint("status IN ('pending','completed','refunded','cancelled')", name="purchase_status"))


class CreatorProfile(Base):
    __tablename__ = "creator_profiles"
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), primary_key=True)
    handle: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    bio: Mapped[str | None] = mapped_column(String(500))
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="pending")
    payout_provider_ref: Mapped[str | None] = mapped_column(String(120))
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = updated_column()
    __table_args__ = (CheckConstraint("status IN ('pending','active','suspended')", name="creator_status"),)


class CreatorLedgerEntry(Base):
    __tablename__ = "creator_ledger_entries"
    id: Mapped[uuid.UUID] = id_column()
    creator_user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("creator_profiles.user_id", ondelete="RESTRICT"), nullable=False)
    outfit_purchase_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("outfit_purchases.id", ondelete="RESTRICT"), unique=True)
    entry_type: Mapped[str] = mapped_column(String(20), nullable=False, server_default="purchase")
    direction: Mapped[str] = mapped_column(String(10), nullable=False, server_default="credit")
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, server_default="INR")
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="pending")
    idempotency_key: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    created_at: Mapped[datetime] = created_column()
    __table_args__ = (CheckConstraint("entry_type IN ('purchase','adjustment','payout')", name="ledger_type"), CheckConstraint("direction IN ('credit','debit')", name="ledger_direction"), CheckConstraint("amount >= 0", name="ledger_amount"), CheckConstraint("status IN ('pending','available','reversed','paid')", name="ledger_status"))


class CreatorPayout(Base):
    __tablename__ = "creator_payouts"
    id: Mapped[uuid.UUID] = id_column()
    creator_user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("creator_profiles.user_id", ondelete="RESTRICT"), nullable=False)
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_payout_id: Mapped[str | None] = mapped_column(String(120), unique=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, server_default="INR")
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="pending")
    created_at: Mapped[datetime] = created_column()
    __table_args__ = (CheckConstraint("amount > 0", name="payout_amount"), CheckConstraint("status IN ('pending','processing','paid','failed')", name="payout_status"),)


class SubscriptionPlan(Base):
    __tablename__ = "subscription_plans"
    id: Mapped[uuid.UUID] = id_column()
    code: Mapped[str] = mapped_column(String(40), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, server_default="INR")
    billing_interval: Mapped[str] = mapped_column(String(12), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = updated_column()
    __table_args__ = (CheckConstraint("price >= 0", name="plan_price"), CheckConstraint("billing_interval IN ('month','year')", name="plan_interval"))


class Subscription(Base):
    __tablename__ = "subscriptions"
    id: Mapped[uuid.UUID] = id_column()
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    plan_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subscription_plans.id", ondelete="RESTRICT"), nullable=False)
    provider: Mapped[str] = mapped_column(String(24), nullable=False, server_default="razorpay")
    provider_subscription_id: Mapped[str | None] = mapped_column(String(120), unique=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="created")
    current_period_start: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    current_period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = updated_column()
    __table_args__ = (CheckConstraint("status IN ('created','trialing','active','past_due','cancelled','expired')", name="subscription_status"), Index("ix_subscriptions_user_status", "user_id", "status"))


class SubscriptionEntitlement(Base):
    __tablename__ = "subscription_entitlements"
    id: Mapped[uuid.UUID] = id_column()
    subscription_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("subscriptions.id", ondelete="RESTRICT"), nullable=False)
    code: Mapped[str] = mapped_column(String(60), nullable=False)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_column()
    __table_args__ = (UniqueConstraint("subscription_id", "code", "starts_at"), Index("ix_entitlements_code_end", "code", "ends_at"))


class Post(Base):
    __tablename__ = "posts"
    id: Mapped[uuid.UUID] = id_column()
    author_user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    outfit_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("outfits.id", ondelete="SET NULL"))
    caption: Mapped[str | None] = mapped_column(String(2000))
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="draft")
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = updated_column()
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (CheckConstraint("status IN ('draft','published','hidden','removed')", name="post_status"), Index("ix_posts_author_created", "author_user_id", "created_at"))


class PostMedia(Base):
    __tablename__ = "post_media"
    id: Mapped[uuid.UUID] = id_column()
    post_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), nullable=False)
    media_url: Mapped[str] = mapped_column(Text, nullable=False)
    media_type: Mapped[str] = mapped_column(String(12), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    alt_text: Mapped[str | None] = mapped_column(String(200))
    __table_args__ = (CheckConstraint("media_type IN ('image','video')", name="media_type"),)


class PostComment(Base):
    __tablename__ = "post_comments"
    id: Mapped[uuid.UUID] = id_column()
    post_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), nullable=False)
    author_user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    parent_comment_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("post_comments.id", ondelete="SET NULL"))
    body: Mapped[str] = mapped_column(String(1200), nullable=False)
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = updated_column()
    __table_args__ = (Index("ix_post_comments_post_created", "post_id", "created_at"),)


class PostLike(Base):
    __tablename__ = "post_likes"
    post_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    created_at: Mapped[datetime] = created_column()


class UserFollow(Base):
    __tablename__ = "user_follows"
    follower_user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    followed_user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    created_at: Mapped[datetime] = created_column()
    __table_args__ = (CheckConstraint("follower_user_id <> followed_user_id", name="no_self_follow"),)


class PostSave(Base):
    __tablename__ = "post_saves"
    post_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    created_at: Mapped[datetime] = created_column()


class FitProfile(Base):
    __tablename__ = "fit_profiles"
    id: Mapped[uuid.UUID] = id_column()
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    label: Mapped[str] = mapped_column(String(60), nullable=False)
    height_cm: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    usual_size: Mapped[str | None] = mapped_column(String(30))
    fit_preference: Mapped[str | None] = mapped_column(String(20))
    measurements: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default="{}")
    created_at: Mapped[datetime] = created_column()
    updated_at: Mapped[datetime] = updated_column()
    __table_args__ = (Index("ix_fit_profiles_user", "user_id"),)


class FitRecommendation(Base):
    __tablename__ = "fit_recommendations"
    id: Mapped[uuid.UUID] = id_column()
    fit_profile_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("fit_profiles.id", ondelete="CASCADE"), nullable=False)
    product_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("products.id", ondelete="SET NULL"))
    variant_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("product_variants.id", ondelete="SET NULL"))
    recommendation: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    model_version: Mapped[str | None] = mapped_column(String(80))
    created_at: Mapped[datetime] = created_column()


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[uuid.UUID] = id_column()
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    notification_type: Mapped[str] = mapped_column(String(40), nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, server_default="{}")
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = created_column()
    __table_args__ = (Index("ix_notifications_user_created", "user_id", "created_at"),)


class CreatorRevenueShareRule(Base):
    __tablename__ = "creator_revenue_share_rules"
    id: Mapped[uuid.UUID] = id_column()
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    share_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, server_default="INR")
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    effective_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")
    created_at: Mapped[datetime] = created_column()
    __table_args__ = (
        CheckConstraint("share_percent > 0 AND share_percent <= 100", name="valid_share_percent"),
        Index("ix_creator_revenue_share_rules_active_dates", "is_active", "effective_from", "effective_until"),
    )


class CreatorPayoutItem(Base):
    __tablename__ = "creator_payout_items"
    payout_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("creator_payouts.id", ondelete="RESTRICT"), primary_key=True)
    ledger_entry_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("creator_ledger_entries.id", ondelete="RESTRICT"), primary_key=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    created_at: Mapped[datetime] = created_column()
    __table_args__ = (CheckConstraint("amount > 0", name="positive_payout_item"),)
