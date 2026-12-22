# AUDEGENCY database architecture

Status: Phase 2 design baseline  
Target: PostgreSQL 17 + SQLAlchemy 2 async + Alembic  
Scope: relational model for the agreed AUDEGENCY product; this document is the source of truth before ORM models and migrations are written.

## 1. Design principles

- Use UUID primary keys for domain entities.
- Store money as NUMERIC(12,2) with an explicit ISO currency code; never use floating-point columns for money.
- Store timestamps as timezone-aware TIMESTAMPTZ in UTC.
- Keep authentication credentials separate from profile data. Store only strong password hashes, never plaintext passwords.
- Keep product styles separate from sellable variants/SKUs. Inventory belongs to a variant, not a product.
- Use relational join tables for many-to-many relationships; do not store lists of product IDs in JSON.
- Use JSONB only for provider payload snapshots or evolving AI metadata, not core relationships.
- Use status strings with CHECK constraints initially rather than PostgreSQL ENUMs, which are harder to evolve during a hackathon.
- Record financial movements in an append-only creator ledger. Do not calculate creator earnings from a mutable balance alone.
- Payment providers handle card/bank details. Store provider references and transaction state, never raw card numbers or CVVs.

## 2. High-level ER diagram

~~~mermaid
erDiagram
  USERS ||--|| USER_PROFILES : has
  USERS ||--o{ AUTH_SESSIONS : opens
  USERS ||--o{ ADDRESSES : saves
  USERS ||--o{ CARTS : owns
  CARTS ||--o{ CART_ITEMS : contains
  USERS ||--o{ ORDERS : places
  ORDERS ||--|{ ORDER_ITEMS : contains
  USERS ||--o{ WISHLISTS : owns
  WISHLISTS ||--o{ WISHLIST_ITEMS : contains
  CATEGORIES ||--o{ PRODUCTS : classifies
  PRODUCTS ||--o{ PRODUCT_VARIANTS : offers
  PRODUCT_VARIANTS ||--o{ INVENTORY_ITEMS : stocked_as
  PRODUCTS ||--o{ OUTFIT_ITEMS : used_in
  OUTFITS ||--o{ OUTFIT_ITEMS : contains
  USERS ||--o{ OUTFITS : creates
  USERS ||--o| CREATOR_PROFILES : may_be
  USERS ||--o{ POSTS : publishes
  POSTS ||--o{ POST_COMMENTS : has
  POSTS ||--o{ POST_LIKES : receives
  USERS ||--o{ POST_LIKES : gives
  USERS ||--o{ USER_FOLLOWS : follows
  USERS ||--o{ SUBSCRIPTIONS : has
  USERS ||--o{ FIT_PROFILES : configures
  FIT_PROFILES ||--o{ FIT_RECOMMENDATIONS : produces
  CREATOR_PROFILES ||--o{ CREATOR_LEDGER_ENTRIES : earns
  USERS ||--o{ NOTIFICATIONS : receives
~~~

The diagram is intentionally high-level. The detailed table responsibilities and constraints below are authoritative.

## 3. Identity and account

### users
- id UUID PK
- email normalized lowercase VARCHAR(320) UNIQUE NOT NULL
- password_hash VARCHAR(255) NOT NULL
- role VARCHAR(20) NOT NULL DEFAULT 'customer' — CHECK: customer, admin
- is_active BOOLEAN NOT NULL DEFAULT TRUE
- email_verified_at TIMESTAMPTZ NULL
- created_at, updated_at TIMESTAMPTZ NOT NULL

Keep creator status in creator_profiles, not in the global role. A customer can become a creator without changing authorization roles.

### user_profiles
- user_id UUID PK/FK -> users.id ON DELETE CASCADE
- display_name VARCHAR(80), username VARCHAR(30) UNIQUE, bio VARCHAR(500), avatar_url TEXT
- style_preferences JSONB NOT NULL DEFAULT '{}', only for non-relational preference attributes
- created_at, updated_at

### auth_sessions
- id UUID PK, user_id FK, refresh_token_hash VARCHAR(255) UNIQUE NOT NULL
- expires_at TIMESTAMPTZ NOT NULL, revoked_at TIMESTAMPTZ NULL, created_at
- Store a hash of refresh tokens, not the raw token. Index user_id and expires_at.

### addresses
- id UUID PK, user_id FK, recipient/contact fields, address lines, city, state, postal_code, country_code
- is_default BOOLEAN, created_at, updated_at
- Do not make address text globally unique.

## 4. Catalog and inventory

### categories
- id UUID PK, parent_id UUID NULL FK -> categories.id
- name VARCHAR(80), slug VARCHAR(100) UNIQUE, is_active BOOLEAN, timestamps
- Parent-child hierarchy supports categories and subcategories.

### products
- id UUID PK, category_id FK
- name VARCHAR(180), slug VARCHAR(200) UNIQUE, description TEXT
- brand VARCHAR(100), gender_target VARCHAR(30), occasion_tags TEXT[]
- is_active BOOLEAN, created_at, updated_at
- Product is the style/listing; it is not a particular size or color.

### product_variants
- id UUID PK, product_id FK
- sku VARCHAR(80) UNIQUE NOT NULL, size VARCHAR(30), color VARCHAR(40)
- price NUMERIC(12,2) NOT NULL CHECK (price >= 0), currency CHAR(3) NOT NULL DEFAULT 'INR'
- is_active BOOLEAN, timestamps
- Each size/color combination is a separate variant/SKU.

### inventory_items
- variant_id UUID PK/FK -> product_variants.id
- quantity_available INTEGER NOT NULL CHECK (quantity_available >= 0)
- updated_at
- Keep inventory independent from product descriptions and outfit composition.

### product_images
- id UUID PK, product_id FK, image_url TEXT NOT NULL, alt_text VARCHAR(200), sort_order INTEGER, is_primary BOOLEAN
- Index product_id; enforce at most one primary image per product with a partial unique index.

## 5. Shopping

### carts
- id UUID PK, user_id FK, status VARCHAR(20) CHECK: active, converted, abandoned
- created_at, updated_at
- A user can retain old carts; use a partial unique index to allow only one active cart per user.

### cart_items
- id UUID PK, cart_id FK, variant_id FK
- quantity INTEGER NOT NULL CHECK (quantity > 0), created_at, updated_at
- Unique constraint (cart_id, variant_id); re-check price and stock at checkout.

### wishlists and wishlist_items
- wishlists: id UUID PK, user_id FK, name VARCHAR(80), created_at, updated_at
- wishlist_items: wishlist_id FK, product_id FK, created_at; composite PK (wishlist_id, product_id).

### orders
- id UUID PK, user_id FK, order_number VARCHAR(32) UNIQUE
- status VARCHAR(24) CHECK: pending, confirmed, processing, shipped, delivered, cancelled, refunded
- Immutable checkout totals: subtotal, discount_total, shipping_total, tax_total, grand_total NUMERIC(12,2); currency CHAR(3)
- Snapshot shipping address fields on the order so later address edits do not rewrite history.
- placed_at, created_at, updated_at

### order_items
- id UUID PK, order_id FK, variant_id FK NULL
- Snapshot product_name, sku, selected_size, selected_color, unit_price, quantity, line_total
- Variant may be nullable to preserve order history if catalog records are later removed; keep the snapshots.

### payments
- id UUID PK, order_id FK, provider VARCHAR(40), provider_payment_id VARCHAR(120)
- status VARCHAR(20) CHECK: created, pending, succeeded, failed, refunded
- amount NUMERIC(12,2), currency CHAR(3), provider_payload JSONB NULL, timestamps
- Unique (provider, provider_payment_id) where provider ID is present. Never store card data.

## 6. Style Studio and creator content

### outfits
- id UUID PK, creator_user_id FK -> users.id NULL for platform-curated looks
- title VARCHAR(120), description VARCHAR(600), visibility VARCHAR(20) CHECK: private, unlisted, public
- access_tier VARCHAR(20) CHECK: free, premium
- status VARCHAR(20) CHECK: draft, published, archived
- outfit_source VARCHAR(20) CHECK: platform, user
- cover_image_url TEXT NULL, published_at TIMESTAMPTZ NULL, timestamps
- Platform-curated outfits have outfit_source='platform' and no creator. User-created outfits belong to a user.

### outfit_items
- id UUID PK, outfit_id FK, product_id FK, variant_id FK NULL
- slot VARCHAR(24) CHECK: top, bottom, footwear, accessory, outerwear, other
- sort_order INTEGER, created_at
- A nullable variant allows an outfit to recommend a product without locking a specific size.

### creator_profiles
- user_id UUID PK/FK -> users.id, handle VARCHAR(40) UNIQUE, bio VARCHAR(500)
- status VARCHAR(20) CHECK: pending, active, suspended
- payout_provider_ref VARCHAR(120) NULL (provider token/reference only), timestamps
- Payout onboarding and eligibility are separate from ordinary user identity.

### creator_ledger_entries
- id UUID PK, creator_user_id FK -> creator_profiles.user_id
- source_type VARCHAR(30) CHECK: outfit_unlock, campaign, adjustment, payout
- source_id UUID NULL, direction VARCHAR(10) CHECK: credit, debit
- amount NUMERIC(12,2) CHECK (amount >= 0), currency CHAR(3)
- status VARCHAR(20) CHECK: pending, available, reversed, paid
- created_at; unique idempotency key for the originating revenue event.
- Ledger rows are append-only; corrections use compensating entries. Payouts link to the provider transfer reference.

## 7. Community

### posts
- id UUID PK, author_user_id FK -> users.id, outfit_id FK NULL
- caption VARCHAR(2000), status VARCHAR(20) CHECK: draft, published, hidden, removed
- created_at, updated_at, published_at

### post_media
- id UUID PK, post_id FK, media_url TEXT, media_type VARCHAR(12) CHECK: image, video
- sort_order INTEGER, alt_text VARCHAR(200)

### post_comments
- id UUID PK, post_id FK, author_user_id FK, parent_comment_id UUID NULL FK -> post_comments.id
- body VARCHAR(1200), created_at, updated_at; index (post_id, created_at).

### post_likes
- post_id FK, user_id FK, created_at; composite PK (post_id, user_id).

### user_follows
- follower_user_id FK -> users.id, followed_user_id FK -> users.id, created_at
- Composite PK; CHECK follower_user_id != followed_user_id.

### post_saves
- post_id FK, user_id FK, created_at; composite PK (post_id, user_id).

## 8. Premium, fit and notifications

### subscription_plans
- id UUID PK, code VARCHAR(40) UNIQUE, name VARCHAR(80)
- price NUMERIC(12,2), currency CHAR(3), billing_interval VARCHAR(12) CHECK: month, year
- is_active BOOLEAN, timestamps.

### subscriptions
- id UUID PK, user_id FK, plan_id FK
- provider VARCHAR(40), provider_subscription_id VARCHAR(120)
- status VARCHAR(20) CHECK: trialing, active, past_due, cancelled, expired
- current_period_start, current_period_end, cancelled_at TIMESTAMPTZ, timestamps
- Store provider identifiers and state, not payment credentials.

### fit_profiles
- id UUID PK, user_id FK, label VARCHAR(60)
- height_cm NUMERIC(5,2) NULL, usual_size VARCHAR(30) NULL, fit_preference VARCHAR(20) NULL
- measurements JSONB NOT NULL DEFAULT '{}', created_at, updated_at
- Treat measurements as sensitive personal data: collect only what the feature needs, restrict access, and support deletion.

### fit_recommendations
- id UUID PK, fit_profile_id FK, product_id FK NULL, variant_id FK NULL
- recommendation JSONB NOT NULL, model_version VARCHAR(80) NULL, created_at
- Recommendation is guidance, not a guaranteed fit claim.

### notifications
- id UUID PK, user_id FK, type VARCHAR(40), payload JSONB NOT NULL DEFAULT '{}'
- read_at TIMESTAMPTZ NULL, created_at; index (user_id, created_at DESC).

## 9. Important indexes and constraints

- Unique normalized user email, username, category slug, product slug, SKU, order number, creator handle and subscription plan code.
- Foreign-key indexes for high-volume lookup paths (cart by user/status, order by user/date, posts by author/date, comments by post/date, notifications by user/date).
- Composite unique keys on cart item, wishlist item, post like/save and follow relationships.
- CHECK constraints for positive quantities, non-negative prices/amounts, valid statuses and no self-follow.
- Partial unique indexes for one active cart per user and one primary image per product.
- Use ON DELETE CASCADE for dependent join rows and sessions; use RESTRICT/nullable references for financial/order history. Avoid cascading deletion of orders, payments or ledger entries.

## 10. Build sequence

1. Identity: users, user_profiles, auth_sessions, addresses.
2. Catalog: categories, products, variants, inventory, product_images.
3. Shopping: carts, cart_items, wishlists, wishlist_items, orders, order_items, payments.
4. Style Studio: outfits, outfit_items, creator_profiles.
5. Community: posts, post_media, comments, likes, follows, saves.
6. Monetization: plans, subscriptions, creator ledger.
7. Smart Fit and notifications.

For each stage: implement SQLAlchemy models, register model modules with Alembic metadata, generate a migration, inspect the migration, run it locally, add model/constraint tests, then commit.

## 11. Decisions to confirm before ORM implementation

- Whether guest checkout is in scope (current model assumes authenticated checkout).
- Platform-curated outfits share the outfits table, using outfit_source='platform' and nullable creator (recommended).
- Exact premium entitlement rules and creator revenue-share formula (keep configurable; do not hard-code percentages in schema).
- Shipping/tax provider and payment gateway (provider-neutral references are used for now).
- Product attributes and size charts vary by category; begin with variant size/color and add normalized size-chart tables when real catalog data is available.

## 12. Out of scope for the first database release

Search indexing, recommendation analytics/event warehouse, inventory reservation/warehouse transfers, returns/refunds workflow, coupons, moderation audit trails and creator payout tax documents. Add these when product requirements and integrations are confirmed.


---

## Confirmed Phase 2 decisions

- Razorpay is the initial payment provider. Provider fields remain generic so another gateway can be added. Store provider references only; never store card numbers, CVVs, UPI PINs, bank passwords or other payment credentials.
- Creator earnings come from completed one-time purchases of creator-created outfits. The creator ledger records receivables; effective-dated creator revenue-share rules keep the percentage configurable; payout items allocate ledger entries to payouts.
- Inventory locations distinguish platform-owned stock from external-seller stock. Product listings are owned by seller accounts and variant stock is tracked per location.
- Platform-curated outfits can be free. User-created outfits can be subscription-gated or individually purchased. Access checks must validate an active entitlement or a completed purchase in the service layer.
- Payment intents carry a purpose and business reference. Webhook event IDs are unique per provider for idempotent processing. Verify Razorpay webhook signatures before fulfilling an order, unlocking an outfit or crediting a creator.
- Order lines and shipping details are snapshots so later catalog or address edits do not rewrite transaction history.

The implementation is delivered in Alembic revisions 0003 and 0004. Apply with `alembic upgrade head` from the backend directory. This milestone establishes the database schema; payment API calls, webhook endpoints, order fulfilment and creator payout execution are later integration work. Create payment amounts server-side from database totals and use Razorpay test mode during development. Payment/payout accounts must be operated by an eligible adult or registered business wherever provider rules require it. Fit measurements should be treated as sensitive profile data and access restricted.
