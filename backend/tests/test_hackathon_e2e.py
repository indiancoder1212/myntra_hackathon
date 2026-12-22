"""Database-backed acceptance test for the primary hackathon user journey."""

from uuid import uuid4

import httpx
import pytest

from app.db.session import AsyncSessionFactory, engine
from app.main import app
from app.models import (
    Category,
    InventoryLocation,
    InventoryStock,
    Product,
    ProductVariant,
    SellerAccount,
)


@pytest.mark.asyncio
async def test_account_shopping_and_publishing_journey() -> None:
    """Exercise auth, catalog, cart, wishlist, unpaid checkout and community APIs."""
    suffix = uuid4().hex
    async with AsyncSessionFactory() as session:
        seller = SellerAccount(
            business_name=f"Integration Seller {suffix}",
            seller_type="platform",
            status="active",
        )
        category = Category(name=f"Integration Category {suffix}", slug=f"integration-{suffix}")
        session.add_all([seller, category])
        await session.flush()

        product = Product(
            seller_id=seller.id,
            category_id=category.id,
            name="Integration Test Shirt",
            slug=f"integration-shirt-{suffix}",
            description="Seeded only for the database-backed API journey test.",
            brand="AUDEGENCY Test",
            gender_target="Unisex",
            occasion_tags=["Casual"],
            is_active=True,
        )
        session.add(product)
        await session.flush()

        variant = ProductVariant(
            product_id=product.id,
            sku=f"TEST-{suffix}",
            size="M",
            color="Blue",
            price=250,
            currency="INR",
            is_active=True,
        )
        location = InventoryLocation(
            code=f"TEST-{suffix}",
            name="Integration Test Stock",
            owner_type="platform",
            seller_id=None,
        )
        session.add_all([variant, location])
        await session.flush()
        session.add(
            InventoryStock(
                variant_id=variant.id,
                location_id=location.id,
                quantity_available=5,
                quantity_reserved=0,
            )
        )
        product_id = product.id
        variant_id = variant.id
        seller_id = seller.id
        await session.commit()

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        first_email = f"journey-{suffix}@example.com"
        registered = await client.post(
            "/api/v1/auth/register",
            json={
                "email": first_email,
                "password": "integration-test-password",
                "username": f"journey_{suffix[:12]}",
            },
        )
        assert registered.status_code == 201, registered.text
        first_tokens = registered.json()["tokens"]
        first_auth = {"Authorization": f"Bearer {first_tokens['access_token']}"}

        catalog = await client.get(
            "/api/v1/catalog/products",
            params={"search": "Integration Test Shirt"},
        )
        assert catalog.status_code == 200, catalog.text
        assert any(item["id"] == str(product_id) for item in catalog.json()["items"])

        added = await client.post(
            "/api/v1/cart/items",
            headers=first_auth,
            json={"variant_id": str(variant_id), "quantity": 2},
        )
        assert added.status_code == 201, added.text
        cart = await client.get("/api/v1/cart", headers=first_auth)
        assert cart.status_code == 200, cart.text
        assert len(cart.json()["items"]) == 1
        assert cart.json()["items"][0]["quantity"] == 2

        saved_product = await client.post(
            f"/api/v1/wishlist/items/{product_id}",
            headers=first_auth,
        )
        assert saved_product.status_code == 201, saved_product.text
        wishlist = await client.get("/api/v1/wishlist", headers=first_auth)
        assert wishlist.status_code == 200, wishlist.text
        assert any(item["id"] == str(product_id) for item in wishlist.json()["items"])

        address = await client.post(
            "/api/v1/addresses",
            headers=first_auth,
            json={
                "recipient_name": "Integration Test",
                "phone_number": "9999999999",
                "address_line1": "1 Test Road",
                "city": "Chandigarh",
                "state": "Chandigarh",
                "postal_code": "160001",
                "country_code": "IN",
                "is_default": True,
            },
        )
        assert address.status_code == 201, address.text

        checkout = await client.post(
            "/api/v1/orders/checkout",
            headers=first_auth,
            json={"address_id": address.json()["id"]},
        )
        assert checkout.status_code == 201, checkout.text
        order = checkout.json()
        assert order["status"] == "pending"
        assert order["payment_status"] == "created"
        assert "not collected" in order["note"].lower()

        history = await client.get("/api/v1/orders", headers=first_auth)
        assert history.status_code == 200, history.text
        assert any(item["id"] == order["order_id"] for item in history.json())

        empty_cart = await client.get("/api/v1/cart", headers=first_auth)
        assert empty_cart.status_code == 200, empty_cart.text
        assert empty_cart.json()["items"] == []

        outfit_response = await client.post(
            "/api/v1/outfits",
            headers=first_auth,
            json={
                "title": "Integration Test Look",
                "description": "Database-backed publishing test.",
                "visibility": "public",
                "access_tier": "free",
            },
        )
        assert outfit_response.status_code == 201, outfit_response.text
        outfit_id = outfit_response.json()["id"]

        outfit_item = await client.post(
            f"/api/v1/outfits/{outfit_id}/items",
            headers=first_auth,
            json={
                "product_id": str(product_id),
                "variant_id": str(variant_id),
                "slot": "top",
                "sort_order": 0,
            },
        )
        assert outfit_item.status_code == 201, outfit_item.text

        published = await client.post(
            f"/api/v1/outfits/{outfit_id}/publish",
            headers=first_auth,
            json={},
        )
        assert published.status_code == 200, published.text
        assert published.json()["status"] == "published"

        immutable_item = await client.post(
            f"/api/v1/outfits/{outfit_id}/items",
            headers=first_auth,
            json={"product_id": str(product_id), "slot": "top"},
        )
        assert immutable_item.status_code == 409

        post = await client.post(
            "/api/v1/community/posts",
            headers=first_auth,
            json={"caption": "Integration journey post.", "outfit_id": outfit_id},
        )
        assert post.status_code == 201, post.text
        post_id = post.json()["id"]

        comment = await client.post(
            f"/api/v1/community/posts/{post_id}/comments",
            headers=first_auth,
            json={"body": "Integration test comment."},
        )
        assert comment.status_code == 201, comment.text
        comments = await client.get(
            f"/api/v1/community/posts/{post_id}/comments",
            headers=first_auth,
        )
        assert comments.status_code == 200, comments.text
        assert any(item["id"] == comment.json()["id"] for item in comments.json())

        liked = await client.post(
            f"/api/v1/community/posts/{post_id}/like",
            headers=first_auth,
        )
        assert liked.status_code == 200 and liked.json()["liked"] is True
        liked_posts = await client.get("/api/v1/community/liked", headers=first_auth)
        assert liked_posts.status_code == 200, liked_posts.text
        assert any(item["id"] == post_id for item in liked_posts.json())

        saved_post = await client.post(
            f"/api/v1/community/posts/{post_id}/save",
            headers=first_auth,
        )
        assert saved_post.status_code == 200 and saved_post.json()["saved"] is True
        saved_posts = await client.get("/api/v1/community/saved", headers=first_auth)
        assert saved_posts.status_code == 200, saved_posts.text
        assert any(item["id"] == post_id for item in saved_posts.json())

        second_user = await client.post(
            "/api/v1/auth/register",
            json={
                "email": f"other-{suffix}@example.com",
                "password": "integration-test-password",
            },
        )
        assert second_user.status_code == 201, second_user.text
        second_auth = {
            "Authorization": f"Bearer {second_user.json()['tokens']['access_token']}"
        }
        followed = await client.post(
            f"/api/v1/community/users/{second_user.json()['user']['id']}/follow",
            headers=first_auth,
        )
        assert followed.status_code == 200, followed.text
        following = await client.get("/api/v1/community/following", headers=first_auth)
        assert following.status_code == 200, following.text
        assert any(
            item["user_id"] == second_user.json()["user"]["id"]
            for item in following.json()
        )

        private_order = await client.get(
            f"/api/v1/orders/{order['order_id']}",
            headers=second_auth,
        )
        assert private_order.status_code == 404

        refreshed = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": first_tokens["refresh_token"]},
        )
        assert refreshed.status_code == 200, refreshed.text
        rejected_old_refresh = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": first_tokens["refresh_token"]},
        )
        assert rejected_old_refresh.status_code == 401

        new_auth = {
            "Authorization": f"Bearer {refreshed.json()['access_token']}"
        }
        logout = await client.post(
            "/api/v1/auth/logout",
            headers=new_auth,
            json={"refresh_token": refreshed.json()["refresh_token"]},
        )
        assert logout.status_code == 204
        rejected_logged_out_refresh = await client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": refreshed.json()["refresh_token"]},
        )
        assert rejected_logged_out_refresh.status_code == 401

        async with AsyncSessionFactory() as session:
            inactive_product = await session.get(Product, product_id)
            assert inactive_product is not None
            inactive_product.is_active = False
            await session.commit()
        inactive_cart_add = await client.post(
            "/api/v1/cart/items",
            headers=first_auth,
            json={"variant_id": str(variant_id), "quantity": 1},
        )
        assert inactive_cart_add.status_code == 404

        async with AsyncSessionFactory() as session:
            active_product = await session.get(Product, product_id)
            seller_account = await session.get(SellerAccount, seller_id)
            assert active_product is not None and seller_account is not None
            active_product.is_active = True
            seller_account.status = "suspended"
            await session.commit()
        suspended_seller_cart_add = await client.post(
            "/api/v1/cart/items",
            headers=first_auth,
            json={"variant_id": str(variant_id), "quantity": 1},
        )
        assert suspended_seller_cart_add.status_code == 404

    await engine.dispose()
