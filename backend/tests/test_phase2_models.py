"""Phase 2 schema registration and key constraint tests."""
from sqlalchemy.orm import configure_mappers

from app.db.base import Base
from app.models import (
    Cart, Category, CreatorLedgerEntry, InventoryLocation, InventoryStock,
    Order, Outfit, OutfitPurchase, PaymentIntent, Product, ProductVariant,
    SellerAccount, Subscription, User, Wishlist, Post, FitProfile,
)


def test_phase_two_models_register_with_metadata() -> None:
    configure_mappers()
    expected = {
        "seller_accounts", "categories", "products", "product_variants",
        "inventory_locations", "inventory_stock", "product_images", "carts",
        "cart_items", "wishlists", "wishlist_items", "orders", "order_items",
        "payment_intents", "payment_transactions", "payment_webhook_events",
        "refunds", "outfits", "outfit_items", "outfit_purchases",
        "creator_profiles", "creator_ledger_entries", "creator_payouts", "creator_revenue_share_rules", "creator_payout_items",
        "subscription_plans", "subscriptions", "subscription_entitlements",
        "posts", "post_media", "post_comments", "post_likes", "user_follows",
        "post_saves", "fit_profiles", "fit_recommendations", "notifications",
    }
    assert expected <= set(Base.metadata.tables)


def test_commerce_and_creator_tables_have_expected_owners() -> None:
    assert "users.id" in str(Cart.__table__.c.user_id.foreign_keys.pop().target_fullname)
    assert "seller_accounts.id" in str(Product.__table__.c.seller_id.foreign_keys.pop().target_fullname)
    assert "product_variants.id" in str(InventoryStock.__table__.c.variant_id.foreign_keys.pop().target_fullname)
    assert "outfits" == OutfitPurchase.__table__.c.outfit_id.foreign_keys.pop().column.table.name
    assert "payment_intents" == PaymentIntent.__tablename__
    assert "creator_ledger_entries" == CreatorLedgerEntry.__tablename__
    assert "subscription_plans" == Subscription.__table__.c.plan_id.foreign_keys.pop().column.table.name
    assert "users" == User.__tablename__
    assert "wishlists" == Wishlist.__tablename__
    assert "posts" == Post.__tablename__
    assert "fit_profiles" == FitProfile.__tablename__
    assert "categories" == Category.__tablename__
    assert "orders" == Order.__tablename__
    assert "seller_accounts" == SellerAccount.__tablename__
    assert "product_variants" == ProductVariant.__tablename__
