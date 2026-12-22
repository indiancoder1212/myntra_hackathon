"""Public catalog endpoints used by Explore and product detail pages."""
from decimal import Decimal
from math import ceil
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.schemas.catalog import CategoryRead, ProductPage, ProductRead
from app.services.catalog import get_product_by_slug, list_categories, list_products

router = APIRouter()


@router.get("/categories", response_model=list[CategoryRead], summary="List active categories")
async def categories(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> list[CategoryRead]:
    return await list_categories(session)


@router.get("/products", response_model=ProductPage, summary="Browse and filter products")
async def products(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 24,
    search: Annotated[str | None, Query(min_length=1, max_length=100)] = None,
    category_id: UUID | None = None,
    occasion: Annotated[str | None, Query(max_length=40)] = None,
    size: Annotated[str | None, Query(max_length=30)] = None,
    min_price: Annotated[Decimal | None, Query(ge=0)] = None,
    max_price: Annotated[Decimal | None, Query(ge=0)] = None,
    in_stock: bool | None = None,
) -> ProductPage:
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="min_price must be less than or equal to max_price",
        )

    items, total = await list_products(
        session,
        page=page,
        page_size=page_size,
        search=search,
        category_id=category_id,
        occasion=occasion,
        size=size,
        min_price=min_price,
        max_price=max_price,
        in_stock=in_stock,
    )
    return ProductPage(
        items=items,
        page=page,
        page_size=page_size,
        total=total,
        pages=ceil(total / page_size) if total else 0,
    )


@router.get("/products/{slug}", response_model=ProductRead, summary="Get product details")
async def product_detail(
    slug: str,
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ProductRead:
    product = await get_product_by_slug(session, slug)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product
