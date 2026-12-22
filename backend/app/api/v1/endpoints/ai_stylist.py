"""Deterministic stylist recommendations using only the active product catalog.

This endpoint intentionally does not call an external AI provider. A provider
adapter can be introduced later without changing the frontend contract.
"""
from decimal import Decimal
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.schemas.catalog import ProductRead
from app.services.catalog import list_products

router = APIRouter()


class StylistRequest(BaseModel):
    prompt: str = Field(default="", max_length=500)
    occasion: str = Field(default="Casual", min_length=2, max_length=40)
    budget_max: Decimal | None = Field(default=None, ge=0, le=1_000_000)
    preferred_colors: list[str] = Field(default_factory=list, max_length=8)


class StylistVariant(BaseModel):
    id: UUID
    sku: str
    size: str | None
    color: str | None
    price: Decimal
    currency: str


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
    variants: list[StylistVariant] = Field(default_factory=list)


class StylistResponse(BaseModel):
    mode: str
    explanation: str
    product_ids: list[UUID]
    products: list[StylistProduct]


def _rank_products(
    products: list[ProductRead],
    prompt: str,
    preferred_colors: list[str],
    budget_max: Decimal | None,
) -> list[ProductRead]:
    words = {word.casefold() for word in prompt.split() if len(word) > 2}
    colors = {color.casefold() for color in preferred_colors}
    scored: list[tuple[int, Decimal, ProductRead]] = []
    for product in products:
        searchable = " ".join(
            [product.name, product.brand or "", product.description or "", *product.occasion_tags]
        ).casefold()
        color_matches = sum(1 for color in colors if color in searchable)
        text_matches = sum(1 for word in words if word in searchable)
        prices = [variant.price for variant in product.variants]
        price = min(prices) if prices else Decimal("0")
        if budget_max is not None and (not prices or price > budget_max):
            continue
        scored.append((text_matches + color_matches * 2, price, product))
    scored.sort(key=lambda row: (-row[0], row[1], row[2].name.casefold()))
    return [row[2] for row in scored[:8]]


@router.post("/stylist", response_model=StylistResponse, summary="Get catalog-based styling suggestions")
async def generate_stylist_ideas(
    payload: StylistRequest,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> StylistResponse:
    products, _ = await list_products(
        session,
        page=1,
        page_size=100,
        occasion=payload.occasion,
        max_price=payload.budget_max,
    )
    if not products:
        products, _ = await list_products(
            session, page=1, page_size=100, max_price=payload.budget_max
        )

    selected = _rank_products(products, payload.prompt, payload.preferred_colors, payload.budget_max)
    output = []
    for product in selected:
        prices = [variant.price for variant in product.variants]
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
                price=min(prices) if prices else None,
                currency=product.variants[0].currency if product.variants else "INR",
                image_url=image,
                variants=[
                    StylistVariant(
                        id=variant.id,
                        sku=variant.sku,
                        size=variant.size,
                        color=variant.color,
                        price=variant.price,
                        currency=variant.currency,
                    )
                    for variant in product.variants
                ],
            )
        )
    return StylistResponse(
        mode="catalog",
        explanation=(
            "Suggestions are ranked from active catalog products using your occasion, "
            "style brief, preferred colors, and budget."
            if output else "No matching active products were found. Try a broader occasion or budget."
        ),
        product_ids=[item.id for item in output],
        products=output,
    )
