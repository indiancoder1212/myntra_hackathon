"""AI-assisted styling recommendations grounded in the active product catalog."""
import json
from decimal import Decimal
from typing import Annotated
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db_session
from app.schemas.catalog import ProductRead
from app.services.catalog import list_products

router = APIRouter()


class StylistRequest(BaseModel):
    prompt: str = Field(default="", max_length=500)
    occasion: str = Field(default="Casual", min_length=2, max_length=40)
    budget_max: Decimal | None = Field(default=None, ge=0, le=1000000)
    preferred_colors: list[str] = Field(default_factory=list, max_length=8)


class StylistProduct(BaseModel):
    id: UUID
    slug: str
    name: str
    brand: str | None
    description: str | None
    category_id: UUID | None
    occasion_tags: list[str]
    price: Decimal | None
    currency: str
    image_url: str | None


class StylistResponse(BaseModel):
    mode: str
    explanation: str
    product_ids: list[UUID]
    products: list[StylistProduct]


def _fallback_rank(products: list[ProductRead], prompt: str, budget_max: Decimal | None) -> list[UUID]:
    words = {word.lower() for word in prompt.split() if len(word) > 2}
    scored: list[tuple[int, UUID]] = []
    for product in products:
        text = " ".join(
            [product.name, product.brand or "", product.description or "", *product.occasion_tags]
        ).lower()
        score = sum(1 for word in words if word in text)
        prices = [variant.price for variant in product.variants]
        if budget_max is not None and prices and min(prices) <= budget_max:
            score += 2
        scored.append((score, product.id))
    return [product_id for _, product_id in sorted(scored, key=lambda item: item[0], reverse=True)]


async def _ask_provider(payload: StylistRequest, products: list[ProductRead]) -> tuple[list[UUID], str] | None:
    if not settings.ai_provider_api_key:
        return None
    catalog = [
        {
            "id": str(product.id),
            "name": product.name,
            "brand": product.brand,
            "description": (product.description or "")[:240],
            "occasion_tags": product.occasion_tags,
            "prices": [str(variant.price) for variant in product.variants[:5]],
        }
        for product in products
    ]
    body = {
        "model": settings.ai_provider_model,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are AUDEGENCY's fashion styling assistant. Recommend only product IDs "
                    "from the supplied catalog. Never invent products, prices, stock, or attributes. "
                    "Return JSON with product_ids (array of IDs, max 8) and explanation (max 500 chars)."
                ),
            },
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "occasion": payload.occasion,
                        "style_brief": payload.prompt,
                        "budget_max": str(payload.budget_max) if payload.budget_max is not None else None,
                        "preferred_colors": payload.preferred_colors,
                        "catalog": catalog,
                    }
                ),
            },
        ],
    }
    url = settings.ai_provider_base_url.rstrip("/") + "/chat/completions"
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.post(
                url,
                json=body,
                headers={"Authorization": f"Bearer {settings.ai_provider_api_key}"},
            )
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
            result = json.loads(content)
            allowed = {product.id for product in products}
            selected = []
            for raw_id in result.get("product_ids", []):
                try:
                    product_id = UUID(str(raw_id))
                except (ValueError, TypeError):
                    continue
                if product_id in allowed and product_id not in selected:
                    selected.append(product_id)
                if len(selected) == 8:
                    break
            explanation = str(result.get("explanation", ""))[:500]
            return selected, explanation or "Suggestions selected from the current catalog."
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError):
        return None


@router.post("/stylist", response_model=StylistResponse, summary="Generate catalog-grounded outfit suggestions")
async def generate_stylist_ideas(
    payload: StylistRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> StylistResponse:
    products, _ = await list_products(
        session,
        page=1,
        page_size=40,
        occasion=payload.occasion,
        max_price=payload.budget_max,
    )
    # A broader catalog fallback is useful when no products carry the requested occasion tag.
    if not products:
        products, _ = await list_products(session, page=1, page_size=40, max_price=payload.budget_max)
    if not products:
        return StylistResponse(
            mode="catalog_fallback",
            explanation="There are no matching active products in the catalog yet.",
            product_ids=[],
            products=[],
        )

    provider_result = await _ask_provider(payload, products)
    if provider_result is None:
        selected_ids = _fallback_rank(products, payload.prompt, payload.budget_max)[:8]
        mode = "catalog_fallback"
        explanation = (
            "AI provider is not configured or temporarily unavailable. These suggestions are "
            "ranked from the active catalog using your brief and budget."
        )
    else:
        selected_ids, explanation = provider_result
        mode = "ai"
        if not selected_ids:
            selected_ids = _fallback_rank(products, payload.prompt, payload.budget_max)[:8]
            explanation = explanation or "No exact AI matches; showing the closest catalog options."

    by_id = {product.id: product for product in products}
    selected_products = [by_id[product_id] for product_id in selected_ids if product_id in by_id]
    category_rows = await session.execute(
        __import__("sqlalchemy").select(__import__("app.models", fromlist=["Category"]).Category)
        .where(
            __import__("app.models", fromlist=["Category"]).Category.id.in_(
                [product.category_id for product in selected_products if product.category_id]
            )
        )
    )
    category_names = {row.id: row.name for row in category_rows.scalars().all()}
    output = []
    for product in selected_products:
        variant_prices = [variant.price for variant in product.variants]
        image = next((item.image_url for item in product.images if item.is_primary), None)
        if image is None and product.images:
            image = product.images[0].image_url
        output.append(
            StylistProduct(
                id=product.id,
                slug=product.slug,
                name=product.name,
                brand=product.brand,
                description=product.description,
                category_id=product.category_id,
                occasion_tags=product.occasion_tags,
                price=min(variant_prices) if variant_prices else None,
                currency=product.variants[0].currency if product.variants else "INR",
                image_url=image,
            )
        )
    return StylistResponse(
        mode=mode,
        explanation=explanation,
        product_ids=[product.id for product in selected_products],
        products=output,
    )
