"""Authenticated commerce, styling, community, creator and account feature APIs.

Payment intents created here are internal records only. A provider adapter and
verified Razorpay webhooks are required before any payment can be marked paid.
"""
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser
from app.db.session import get_db_session
from app.models import (
    Address, Cart, CartItem, CreatorLedgerEntry, CreatorProfile, FitProfile,
    FitRecommendation, InventoryStock, Notification, Order, OrderItem, Outfit,
    OutfitItem, PaymentIntent, Post, PostComment, PostLike, PostSave, Product,
    ProductVariant, SellerAccount, Subscription, SubscriptionPlan, User, UserFollow,
    UserProfile, Wishlist, WishlistItem,
)

router = APIRouter()


class ProfilePatch(BaseModel):
    display_name: str | None = Field(default=None, max_length=80)
    bio: str | None = Field(default=None, max_length=500)
    avatar_url: str | None = Field(default=None, max_length=2000)
    style_preferences: dict[str, Any] | None = None
    username: str | None = Field(default=None, min_length=3, max_length=30, pattern=r"^[a-zA-Z0-9_]+$")


class AddressIn(BaseModel):
    recipient_name: str = Field(min_length=2, max_length=120)
    phone_number: str = Field(min_length=7, max_length=24)
    address_line1: str = Field(min_length=3, max_length=240)
    address_line2: str | None = Field(default=None, max_length=240)
    city: str = Field(min_length=2, max_length=100)
    state: str = Field(min_length=2, max_length=100)
    postal_code: str = Field(min_length=3, max_length=16)
    country_code: str = Field(default="IN", min_length=2, max_length=2)
    is_default: bool = False


class CartItemIn(BaseModel):
    variant_id: UUID
    quantity: int = Field(ge=1, le=20)


class CartQuantityIn(BaseModel):
    quantity: int = Field(ge=1, le=20)


class CheckoutIn(BaseModel):
    address_id: UUID


class OutfitIn(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=600)
    visibility: str = "private"
    access_tier: str = "free"
    price: Decimal | None = Field(default=None, ge=0)
    cover_image_url: str | None = Field(default=None, max_length=2000)


class OutfitItemIn(BaseModel):
    product_id: UUID
    variant_id: UUID | None = None
    slot: str
    sort_order: int = 0


class PostIn(BaseModel):
    caption: str | None = Field(default=None, max_length=2000)
    outfit_id: UUID | None = None


class CommentIn(BaseModel):
    body: str = Field(min_length=1, max_length=1200)


class CreatorIn(BaseModel):
    handle: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_]+$")
    bio: str | None = Field(default=None, max_length=500)


class FitProfileIn(BaseModel):
    label: str = Field(min_length=2, max_length=60)
    height_cm: Decimal | None = Field(default=None, gt=0, le=250)
    usual_size: str | None = Field(default=None, max_length=30)
    fit_preference: str | None = Field(default=None, max_length=20)
    measurements: dict[str, Any] = Field(default_factory=dict)


async def _active_cart(db: AsyncSession, user_id: UUID) -> Cart:
    cart = await db.scalar(select(Cart).where(Cart.user_id == user_id, Cart.status == "active").with_for_update())
    if cart is None:
        cart = Cart(user_id=user_id, status="active")
        db.add(cart)
        await db.flush()
    return cart


@router.get("/profile")
async def get_profile(user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    profile = await db.get(UserProfile, user.id)
    if profile is None:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
        await db.commit()
        await db.refresh(profile)
    return {"user_id": user.id, "email": user.email, "display_name": profile.display_name,
            "username": profile.username, "bio": profile.bio, "avatar_url": profile.avatar_url,
            "style_preferences": profile.style_preferences}


@router.patch("/profile")
async def update_profile(payload: ProfilePatch, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    profile = await db.get(UserProfile, user.id)
    if profile is None:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
    changes = payload.model_dump(exclude_unset=True)
    if "username" in changes and changes["username"]:
        normalized = changes["username"].lower()
        taken = await db.scalar(select(UserProfile.user_id).where(
            UserProfile.username == normalized, UserProfile.user_id != user.id
        ))
        if taken is not None:
            raise HTTPException(409, "This username is already taken")
        changes["username"] = normalized
    for key, value in changes.items():
        setattr(profile, key, value)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "Profile update conflicts with an existing account") from None
    await db.refresh(profile)
    return {"user_id": user.id, "display_name": profile.display_name, "username": profile.username,
            "bio": profile.bio, "avatar_url": profile.avatar_url, "style_preferences": profile.style_preferences}


@router.get("/addresses")
async def list_addresses(user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    rows = await db.scalars(select(Address).where(Address.user_id == user.id).order_by(Address.is_default.desc(), Address.created_at.desc()))
    return list(rows.all())


@router.post("/addresses", status_code=201)
async def create_address(payload: AddressIn, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    if payload.is_default:
        rows = await db.scalars(select(Address).where(Address.user_id == user.id))
        for row in rows:
            row.is_default = False
    address = Address(user_id=user.id, **payload.model_dump())
    db.add(address)
    await db.commit()
    await db.refresh(address)
    return address


@router.patch("/addresses/{address_id}")
async def update_address(address_id: UUID, payload: AddressIn, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    address = await db.scalar(select(Address).where(Address.id == address_id, Address.user_id == user.id).with_for_update())
    if address is None:
        raise HTTPException(404, "Address not found")
    if payload.is_default:
        rows = await db.scalars(select(Address).where(Address.user_id == user.id, Address.id != address_id))
        for row in rows:
            row.is_default = False
    for key, value in payload.model_dump().items():
        setattr(address, key, value)
    await db.commit()
    await db.refresh(address)
    return address


@router.delete("/addresses/{address_id}", status_code=204)
async def delete_address(address_id: UUID, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    address = await db.scalar(select(Address).where(Address.id == address_id, Address.user_id == user.id))
    if address is None:
        raise HTTPException(404, "Address not found")
    await db.delete(address)
    await db.commit()


@router.get("/cart")
async def read_cart(user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    cart = await _active_cart(db, user.id)
    rows = await db.execute(select(CartItem, ProductVariant, Product).join(ProductVariant, CartItem.variant_id == ProductVariant.id)
                            .join(Product, ProductVariant.product_id == Product.id).where(CartItem.cart_id == cart.id))
    items = []
    total = Decimal("0.00")
    for item, variant, product in rows:
        line_total = variant.price * item.quantity
        total += line_total
        items.append({"id": item.id, "variant_id": variant.id, "product_id": product.id,
                      "product_name": product.name, "sku": variant.sku, "size": variant.size,
                      "color": variant.color, "unit_price": variant.price, "quantity": item.quantity,
                      "line_total": line_total, "currency": variant.currency})
    return {"id": cart.id, "items": items, "subtotal": total, "currency": "INR"}


@router.post("/cart/items", status_code=201)
async def add_cart_item(payload: CartItemIn, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    variant = await db.scalar(
        select(ProductVariant)
        .join(Product, Product.id == ProductVariant.product_id)
        .join(SellerAccount, SellerAccount.id == Product.seller_id)
        .where(
            ProductVariant.id == payload.variant_id,
            ProductVariant.is_active.is_(True),
            Product.is_active.is_(True),
            SellerAccount.status == "active",
        )
    )
    if variant is None:
        raise HTTPException(404, "Active product variant not found")
    cart = await _active_cart(db, user.id)
    item = await db.scalar(select(CartItem).where(CartItem.cart_id == cart.id, CartItem.variant_id == variant.id).with_for_update())
    if item:
        if item.quantity + payload.quantity > 20:
            raise HTTPException(422, "A cart line cannot exceed 20 units")
        item.quantity += payload.quantity
    else:
        item = CartItem(cart_id=cart.id, variant_id=variant.id, quantity=payload.quantity)
        db.add(item)
    await db.commit()
    return {"variant_id": variant.id, "quantity": item.quantity}


@router.patch("/cart/items/{item_id}")
async def update_cart_item(item_id: UUID, payload: CartQuantityIn, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    cart = await _active_cart(db, user.id)
    item = await db.scalar(select(CartItem).where(CartItem.id == item_id, CartItem.cart_id == cart.id).with_for_update())
    if item is None:
        raise HTTPException(404, "Cart item not found")
    item.quantity = payload.quantity
    await db.commit()
    return {"id": item.id, "quantity": item.quantity}


@router.delete("/cart/items/{item_id}", status_code=204)
async def remove_cart_item(item_id: UUID, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    cart = await _active_cart(db, user.id)
    item = await db.scalar(select(CartItem).where(CartItem.id == item_id, CartItem.cart_id == cart.id))
    if item is None:
        raise HTTPException(404, "Cart item not found")
    await db.delete(item)
    await db.commit()


@router.get("/wishlist")
async def read_wishlist(user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    wishlist = await db.scalar(select(Wishlist).where(Wishlist.user_id == user.id).order_by(Wishlist.created_at).limit(1))
    if wishlist is None:
        wishlist = Wishlist(user_id=user.id, name="My wishlist")
        db.add(wishlist)
        await db.commit()
        await db.refresh(wishlist)
    rows = await db.execute(select(Product).join(WishlistItem, WishlistItem.product_id == Product.id)
                            .where(WishlistItem.wishlist_id == wishlist.id, Product.is_active.is_(True)))
    return {"id": wishlist.id, "name": wishlist.name, "items": rows.scalars().all()}


@router.post("/wishlist/items/{product_id}", status_code=201)
async def add_wishlist_item(product_id: UUID, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    product = await db.scalar(select(Product).where(Product.id == product_id, Product.is_active.is_(True)))
    if product is None:
        raise HTTPException(404, "Product not found")
    wishlist = await db.scalar(select(Wishlist).where(Wishlist.user_id == user.id).limit(1))
    if wishlist is None:
        wishlist = Wishlist(user_id=user.id, name="My wishlist")
        db.add(wishlist)
        await db.flush()
    exists = await db.get(WishlistItem, {"wishlist_id": wishlist.id, "product_id": product_id})
    if exists is None:
        db.add(WishlistItem(wishlist_id=wishlist.id, product_id=product_id))
    await db.commit()
    return {"wishlist_id": wishlist.id, "product_id": product_id}


@router.delete("/wishlist/items/{product_id}", status_code=204)
async def remove_wishlist_item(product_id: UUID, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    wishlist = await db.scalar(select(Wishlist).where(Wishlist.user_id == user.id).limit(1))
    if wishlist is None:
        raise HTTPException(404, "Wishlist not found")
    item = await db.get(WishlistItem, {"wishlist_id": wishlist.id, "product_id": product_id})
    if item is not None:
        await db.delete(item)
        await db.commit()


@router.post("/orders/checkout", status_code=201)
async def checkout(payload: CheckoutIn, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    address = await db.scalar(select(Address).where(Address.id == payload.address_id, Address.user_id == user.id))
    if address is None:
        raise HTTPException(404, "Shipping address not found")
    cart = await _active_cart(db, user.id)
    rows = (await db.execute(select(CartItem, ProductVariant, Product, SellerAccount)
        .join(ProductVariant, CartItem.variant_id == ProductVariant.id)
        .join(Product, ProductVariant.product_id == Product.id)
        .join(SellerAccount, Product.seller_id == SellerAccount.id)
        .where(CartItem.cart_id == cart.id, ProductVariant.is_active.is_(True), Product.is_active.is_(True), SellerAccount.status == "active")
        .with_for_update())).all()
    cart_items = await db.scalars(
        select(CartItem).where(CartItem.cart_id == cart.id).with_for_update()
    )
    cart_items = list(cart_items.all())
    if not cart_items:
        raise HTTPException(400, "Your cart is empty")
    if len(rows) != len(cart_items):
        raise HTTPException(
            409,
            "One or more cart items are unavailable. Refresh your cart before creating an order.",
        )
    subtotal = Decimal("0.00")
    order_items = []
    for item, variant, product, seller in rows:
        stock_rows = await db.scalars(select(InventoryStock).where(
            InventoryStock.variant_id == variant.id,
            InventoryStock.quantity_available > InventoryStock.quantity_reserved
        ).with_for_update())
        stock = list(stock_rows.all())
        available = sum(s.quantity_available - s.quantity_reserved for s in stock)
        if available < item.quantity:
            raise HTTPException(409, f"Insufficient stock for {product.name}")
        # This stage creates an unpaid order only. Do not reserve stock until a
        # payment provider is configured and a verified payment flow can release
        # expired/failed reservations safely.
        line = variant.price * item.quantity
        subtotal += line
        order_items.append(OrderItem(seller_id=seller.id, product_name=product.name, sku=variant.sku,
            selected_size=variant.size, selected_color=variant.color, unit_price=variant.price,
            quantity=item.quantity, line_total=line, variant_id=variant.id))
    order = Order(user_id=user.id, order_number=f"AUD-{uuid4().hex[:12].upper()}",
        status="pending", subtotal=subtotal, discount_total=0, shipping_total=0, tax_total=0,
        grand_total=subtotal, currency="INR", recipient_name=address.recipient_name,
        phone_number=address.phone_number, address_line1=address.address_line1,
        address_line2=address.address_line2, city=address.city, state=address.state,
        postal_code=address.postal_code, country_code=address.country_code, placed_at=datetime.now(UTC))
    db.add(order)
    await db.flush()
    for oi in order_items:
        oi.order_id = order.id
        db.add(oi)
    cart.status = "converted"
    payment = PaymentIntent(user_id=user.id, purpose="order", reference_id=order.id,
        provider="razorpay", status="created", amount=subtotal, currency="INR",
        idempotency_key=f"order:{order.id}")
    db.add(payment)
    await db.commit()
    return {"order_id": order.id, "order_number": order.order_number, "status": order.status,
            "grand_total": order.grand_total, "currency": order.currency,
            "payment_intent_id": payment.id, "payment_status": "created",
            "note": "Payment is not collected until the Razorpay provider integration is configured."}


@router.get("/orders")
async def list_orders(user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    rows = await db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.created_at.desc()).limit(100))
    return rows.all()


@router.get("/orders/{order_id}")
async def order_detail(order_id: UUID, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    order = await db.scalar(select(Order).where(Order.id == order_id, Order.user_id == user.id))
    if order is None:
        raise HTTPException(404, "Order not found")
    items = await db.scalars(select(OrderItem).where(OrderItem.order_id == order.id))
    return {"order": order, "items": items.all()}


@router.get("/outfits")
async def list_outfits(user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    rows = await db.scalars(select(Outfit).where(
        (Outfit.visibility == "public") & (Outfit.status == "published") |
        (Outfit.creator_user_id == user.id)).order_by(Outfit.created_at.desc()).limit(100))
    return rows.all()


@router.post("/outfits", status_code=201)
async def create_outfit(payload: OutfitIn, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    if payload.visibility not in {"private", "unlisted", "public"} or payload.access_tier not in {"free", "premium", "purchase"}:
        raise HTTPException(422, "Invalid outfit visibility or access tier")
    if payload.access_tier == "purchase" and (payload.price is None or payload.price <= 0):
        raise HTTPException(422, "A paid outfit requires a positive price")
    outfit = Outfit(creator_user_id=user.id, source="user", status="draft", **payload.model_dump())
    db.add(outfit)
    await db.commit()
    await db.refresh(outfit)
    return outfit


@router.get("/outfits/{outfit_id}")
async def outfit_detail(outfit_id: UUID, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    outfit = await db.scalar(select(Outfit).where(
        Outfit.id == outfit_id,
        ((Outfit.visibility == "public") & (Outfit.status == "published"))
        | (Outfit.creator_user_id == user.id),
    ))
    if outfit is None:
        raise HTTPException(404, "Outfit not found")
    items = await db.scalars(select(OutfitItem).where(OutfitItem.outfit_id == outfit.id).order_by(OutfitItem.sort_order))
    return {"outfit": outfit, "items": items.all()}


@router.patch("/outfits/{outfit_id}")
async def update_outfit(outfit_id: UUID, payload: OutfitIn, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    outfit = await db.scalar(select(Outfit).where(
        Outfit.id == outfit_id, Outfit.creator_user_id == user.id, Outfit.status == "draft"
    ).with_for_update())
    if outfit is None:
        raise HTTPException(404, "Editable draft outfit not found")
    if payload.visibility not in {"private", "unlisted", "public"} or payload.access_tier not in {"free", "premium", "purchase"}:
        raise HTTPException(422, "Invalid outfit visibility or access tier")
    if payload.access_tier == "purchase" and (payload.price is None or payload.price <= 0):
        raise HTTPException(422, "A paid outfit requires a positive price")
    for key, value in payload.model_dump().items():
        setattr(outfit, key, value)
    await db.commit()
    await db.refresh(outfit)
    return outfit


@router.delete("/outfits/{outfit_id}", status_code=204)
async def delete_outfit(outfit_id: UUID, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    outfit = await db.scalar(select(Outfit).where(
        Outfit.id == outfit_id, Outfit.creator_user_id == user.id, Outfit.status == "draft"
    ))
    if outfit is None:
        raise HTTPException(404, "Editable draft outfit not found")
    await db.delete(outfit)
    await db.commit()


@router.post("/outfits/{outfit_id}/items", status_code=201)
async def add_outfit_item(outfit_id: UUID, payload: OutfitItemIn, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    outfit = await db.scalar(select(Outfit).where(Outfit.id == outfit_id, Outfit.creator_user_id == user.id))
    product = await db.scalar(select(Product).where(Product.id == payload.product_id, Product.is_active.is_(True)))
    if outfit is None:
        raise HTTPException(404, "Outfit not found")
    if outfit.status != "draft":
        raise HTTPException(409, "Only draft outfits can be changed")
    if product is None:
        raise HTTPException(404, "Product not found")
    if payload.variant_id and await db.scalar(select(ProductVariant.id).where(ProductVariant.id == payload.variant_id, ProductVariant.product_id == product.id)) is None:
        raise HTTPException(422, "Variant does not belong to this product")
    if payload.slot not in {"top", "bottom", "footwear", "accessory", "outerwear", "other"}:
        raise HTTPException(422, "Invalid outfit slot")
    item = OutfitItem(outfit_id=outfit.id, **payload.model_dump())
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.post("/outfits/{outfit_id}/publish")
async def publish_outfit(outfit_id: UUID, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    outfit = await db.scalar(select(Outfit).where(Outfit.id == outfit_id, Outfit.creator_user_id == user.id).with_for_update())
    if outfit is None:
        raise HTTPException(404, "Outfit not found")
    if outfit.status != "draft":
        raise HTTPException(409, "Only draft outfits can be published")
    count = await db.scalar(select(func.count()).select_from(OutfitItem).where(OutfitItem.outfit_id == outfit.id))
    if not count:
        raise HTTPException(400, "Add at least one product before publishing")
    outfit.status = "published"
    outfit.published_at = datetime.now(UTC)
    await db.commit()
    return {"id": outfit.id, "status": outfit.status, "published_at": outfit.published_at}


@router.get("/community/posts")
async def community_feed(user: CurrentUser, db: AsyncSession = Depends(get_db_session), page: int = Query(1, ge=1)):
    rows = await db.scalars(select(Post).where(Post.status == "published").order_by(Post.published_at.desc()).offset((page-1)*20).limit(20))
    return rows.all()


@router.post("/community/posts", status_code=201)
async def create_post(payload: PostIn, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    if payload.outfit_id:
        outfit = await db.scalar(select(Outfit).where(
            Outfit.id == payload.outfit_id,
            Outfit.visibility == "public",
            Outfit.status == "published",
        ))
        if outfit is None:
            raise HTTPException(404, "A community post can only reference a published public outfit")
    post = Post(author_user_id=user.id, caption=payload.caption, outfit_id=payload.outfit_id,
        status="published", published_at=datetime.now(UTC))
    db.add(post)
    await db.commit()
    await db.refresh(post)
    return post


@router.get("/community/posts/{post_id}/comments")
async def list_post_comments(post_id: UUID, user: CurrentUser, db: AsyncSession = Depends(get_db_session),
                             page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    post = await db.scalar(select(Post.id).where(Post.id == post_id, Post.status == "published"))
    if post is None:
        raise HTTPException(404, "Post not found")
    rows = await db.scalars(select(PostComment).where(PostComment.post_id == post_id)
                            .order_by(PostComment.created_at.asc()).offset((page - 1) * page_size).limit(page_size))
    return rows.all()


@router.delete("/community/posts/{post_id}/comments/{comment_id}", status_code=204)
async def delete_post_comment(post_id: UUID, comment_id: UUID, user: CurrentUser,
                              db: AsyncSession = Depends(get_db_session)):
    comment = await db.scalar(select(PostComment).where(
        PostComment.id == comment_id, PostComment.post_id == post_id,
        PostComment.author_user_id == user.id
    ))
    if comment is None:
        raise HTTPException(404, "Comment not found")
    await db.delete(comment)
    await db.commit()


@router.post("/community/posts/{post_id}/save")
async def toggle_post_save(post_id: UUID, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    post = await db.scalar(select(Post).where(Post.id == post_id, Post.status == "published"))
    if post is None:
        raise HTTPException(404, "Post not found")
    saved = await db.get(PostSave, {"post_id": post_id, "user_id": user.id})
    if saved:
        await db.delete(saved)
        is_saved = False
    else:
        db.add(PostSave(post_id=post_id, user_id=user.id))
        is_saved = True
    await db.commit()
    return {"post_id": post_id, "saved": is_saved}


@router.get("/community/saved")
async def saved_posts(user: CurrentUser, db: AsyncSession = Depends(get_db_session),
                      page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    rows = await db.scalars(select(Post).join(PostSave, PostSave.post_id == Post.id).where(
        PostSave.user_id == user.id, Post.status == "published"
    ).order_by(PostSave.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
    return rows.all()


@router.get("/community/liked")
async def liked_posts(user: CurrentUser, db: AsyncSession = Depends(get_db_session),
                      page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100)):
    rows = await db.scalars(select(Post).join(PostLike, PostLike.post_id == Post.id).where(
        PostLike.user_id == user.id, Post.status == "published"
    ).order_by(PostLike.created_at.desc()).offset((page - 1) * page_size).limit(page_size))
    return rows.all()


@router.post("/community/users/{target_user_id}/follow")
async def toggle_follow(target_user_id: UUID, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    if target_user_id == user.id:
        raise HTTPException(422, "You cannot follow your own account")
    target = await db.scalar(select(User.id).where(User.id == target_user_id, User.is_active.is_(True)))
    if target is None:
        raise HTTPException(404, "User not found")
    follow = await db.get(UserFollow, {"follower_user_id": user.id, "followed_user_id": target_user_id})
    if follow:
        await db.delete(follow)
        following = False
    else:
        db.add(UserFollow(follower_user_id=user.id, followed_user_id=target_user_id))
        following = True
    await db.commit()
    return {"user_id": target_user_id, "following": following}


@router.get("/community/following")
async def following_users(user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    rows = await db.execute(
        select(User.id, UserProfile.username, UserProfile.display_name)
        .join(UserFollow, UserFollow.followed_user_id == User.id)
        .outerjoin(UserProfile, UserProfile.user_id == User.id)
        .where(UserFollow.follower_user_id == user.id)
        .order_by(UserProfile.username.asc().nulls_last(), User.id.asc())
    )
    return [
        {"user_id": row.id, "username": row.username, "display_name": row.display_name}
        for row in rows
    ]


@router.post("/community/posts/{post_id}/like")
async def toggle_like(post_id: UUID, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    post = await db.scalar(select(Post).where(Post.id == post_id, Post.status == "published"))
    if post is None:
        raise HTTPException(404, "Post not found")
    like = await db.get(PostLike, {"post_id": post_id, "user_id": user.id})
    if like:
        await db.delete(like)
        liked = False
    else:
        db.add(PostLike(post_id=post_id, user_id=user.id))
        liked = True
    await db.commit()
    return {"post_id": post_id, "liked": liked}


@router.post("/community/posts/{post_id}/comments", status_code=201)
async def comment_post(post_id: UUID, payload: CommentIn, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    post = await db.scalar(select(Post).where(Post.id == post_id, Post.status == "published"))
    if post is None:
        raise HTTPException(404, "Post not found")
    comment = PostComment(post_id=post_id, author_user_id=user.id, body=payload.body)
    db.add(comment)
    await db.commit()
    await db.refresh(comment)
    return comment


@router.post("/creators/apply", status_code=201)
async def creator_apply(payload: CreatorIn, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    existing = await db.get(CreatorProfile, user.id)
    if existing:
        raise HTTPException(409, "Creator profile already exists")
    creator = CreatorProfile(user_id=user.id, handle=payload.handle.lower(), bio=payload.bio, status="pending")
    db.add(creator)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "This creator handle is already in use") from None
    return {"user_id": creator.user_id, "handle": creator.handle, "status": creator.status}


@router.get("/creators/dashboard")
async def creator_dashboard(user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    creator = await db.get(CreatorProfile, user.id)
    if creator is None:
        raise HTTPException(404, "Creator profile not found")
    entries = await db.scalars(select(CreatorLedgerEntry).where(CreatorLedgerEntry.creator_user_id == user.id).order_by(CreatorLedgerEntry.created_at.desc()).limit(100))
    credits = await db.scalar(select(func.coalesce(func.sum(CreatorLedgerEntry.amount), 0)).where(
        CreatorLedgerEntry.creator_user_id == user.id, CreatorLedgerEntry.direction == "credit",
        CreatorLedgerEntry.status == "available"))
    debits = await db.scalar(select(func.coalesce(func.sum(CreatorLedgerEntry.amount), 0)).where(
        CreatorLedgerEntry.creator_user_id == user.id, CreatorLedgerEntry.direction == "debit",
        CreatorLedgerEntry.status == "available"))
    outfits = await db.scalars(select(Outfit).where(Outfit.creator_user_id == user.id).order_by(Outfit.created_at.desc()).limit(100))
    return {"creator": {"handle": creator.handle, "status": creator.status},
            "available_balance": credits - debits, "ledger": entries.all(), "outfits": outfits.all(),
            "note": "Payout execution requires a configured payout provider and verified creator account."}


@router.patch("/fit/profiles/{profile_id}")
async def update_fit_profile(profile_id: UUID, payload: FitProfileIn, user: CurrentUser,
                             db: AsyncSession = Depends(get_db_session)):
    profile = await db.scalar(select(FitProfile).where(
        FitProfile.id == profile_id, FitProfile.user_id == user.id
    ).with_for_update())
    if profile is None:
        raise HTTPException(404, "Fit profile not found")
    for key, value in payload.model_dump().items():
        setattr(profile, key, value)
    await db.commit()
    await db.refresh(profile)
    return profile


@router.delete("/fit/profiles/{profile_id}", status_code=204)
async def delete_fit_profile(profile_id: UUID, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    profile = await db.scalar(select(FitProfile).where(
        FitProfile.id == profile_id, FitProfile.user_id == user.id
    ))
    if profile is None:
        raise HTTPException(404, "Fit profile not found")
    await db.delete(profile)
    await db.commit()


@router.get("/fit/profiles")
async def list_fit_profiles(user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    rows = await db.scalars(select(FitProfile).where(FitProfile.user_id == user.id).order_by(FitProfile.created_at.desc()))
    return rows.all()


@router.post("/fit/profiles", status_code=201)
async def create_fit_profile(payload: FitProfileIn, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    profile = FitProfile(user_id=user.id, **payload.model_dump())
    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return profile


@router.post("/fit/profiles/{profile_id}/recommendations")
async def fit_recommendations(profile_id: UUID, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    profile = await db.scalar(select(FitProfile).where(FitProfile.id == profile_id, FitProfile.user_id == user.id))
    if profile is None:
        raise HTTPException(404, "Fit profile not found")
    # Transparent baseline: size-match only; this is not an ML prediction or a guarantee of fit.
    if not profile.usual_size:
        return {"items": [], "method": "size-match-baseline", "message": "Add your usual size to get basic size matches."}
    variants = await db.scalars(select(ProductVariant).where(ProductVariant.is_active.is_(True), ProductVariant.size.ilike(profile.usual_size)).limit(30))
    results = []
    for variant in variants:
        rec = {"reason": "Variant size matches your saved usual size.", "fit_preference": profile.fit_preference}
        row = FitRecommendation(fit_profile_id=profile.id, product_id=variant.product_id, variant_id=variant.id, recommendation=rec, model_version="baseline-size-match-v1")
        db.add(row)
        results.append({"product_id": variant.product_id, "variant_id": variant.id, "size": variant.size, "recommendation": rec})
    await db.commit()
    return {"items": results, "method": "size-match-baseline", "disclaimer": "Use the brand size chart; this is a basic suggestion, not a fit guarantee."}


@router.get("/subscriptions/plans")
async def subscription_plans(db: AsyncSession = Depends(get_db_session)):
    rows = await db.scalars(select(SubscriptionPlan).where(SubscriptionPlan.is_active.is_(True)).order_by(SubscriptionPlan.price.asc()))
    return rows.all()


@router.post("/subscriptions", status_code=201)
async def start_subscription(plan_id: UUID, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    plan = await db.scalar(select(SubscriptionPlan).where(SubscriptionPlan.id == plan_id, SubscriptionPlan.is_active.is_(True)))
    if plan is None:
        raise HTTPException(404, "Subscription plan not found")
    active = await db.scalar(select(Subscription).where(Subscription.user_id == user.id, Subscription.status.in_({"created", "trialing", "active"})))
    if active:
        raise HTTPException(409, "An active or pending subscription already exists")
    sub = Subscription(user_id=user.id, plan_id=plan.id, provider="razorpay", status="created")
    db.add(sub)
    await db.flush()
    payment = PaymentIntent(user_id=user.id, purpose="subscription", reference_id=sub.id,
        provider="razorpay", status="created", amount=plan.price, currency=plan.currency,
        idempotency_key=f"subscription:{sub.id}")
    db.add(payment)
    await db.commit()
    return {"subscription_id": sub.id, "status": sub.status, "payment_intent_id": payment.id,
            "amount": plan.price, "currency": plan.currency,
            "note": "Entitlements are not activated until a verified payment-provider event is processed."}


@router.get("/notifications")
async def list_notifications(user: CurrentUser, db: AsyncSession = Depends(get_db_session), unread_only: bool = False):
    query = select(Notification).where(Notification.user_id == user.id)
    if unread_only:
        query = query.where(Notification.read_at.is_(None))
    rows = await db.scalars(query.order_by(Notification.created_at.desc()).limit(100))
    return rows.all()


@router.post("/notifications/{notification_id}/read")
async def mark_notification_read(notification_id: UUID, user: CurrentUser, db: AsyncSession = Depends(get_db_session)):
    notification = await db.scalar(select(Notification).where(Notification.id == notification_id, Notification.user_id == user.id))
    if notification is None:
        raise HTTPException(404, "Notification not found")
    notification.read_at = datetime.now(UTC)
    await db.commit()
    return {"id": notification.id, "read_at": notification.read_at}
