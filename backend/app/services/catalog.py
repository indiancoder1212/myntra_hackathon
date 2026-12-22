"""Database queries for public catalog reads."""
from collections import defaultdict
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Category, InventoryStock, Product, ProductImage, ProductVariant, SellerAccount,
)
from app.schemas.catalog import (
    CategoryRead,
    ProductImageRead,
    ProductRead,
    ProductVariantRead,
)


async def list_categories(session: AsyncSession) -> list[CategoryRead]:
    result = await session.execute(
        select(Category).where(Category.is_active.is_(True)).order_by(Category.name.asc())
    )
    return [CategoryRead.model_validate(row) for row in result.scalars().all()]


async def _hydrate_products(
    session: AsyncSession, products: list[Product]
) -> list[ProductRead]:
    if not products:
        return []

    product_ids = [product.id for product in products]
    variant_result = await session.execute(
        select(ProductVariant)
        .where(
            ProductVariant.product_id.in_(product_ids),
            ProductVariant.is_active.is_(True),
        )
        .order_by(ProductVariant.price.asc(), ProductVariant.size.asc())
    )
    image_result = await session.execute(
        select(ProductImage)
        .where(ProductImage.product_id.in_(product_ids))
        .order_by(ProductImage.is_primary.desc(), ProductImage.sort_order.asc())
    )

    variants_by_product: dict[UUID, list[ProductVariantRead]] = defaultdict(list)
    images_by_product: dict[UUID, list[ProductImageRead]] = defaultdict(list)

    for variant in variant_result.scalars().all():
        variants_by_product[variant.product_id].append(
            ProductVariantRead.model_validate(variant)
        )
    for image in image_result.scalars().all():
        images_by_product[image.product_id].append(ProductImageRead.model_validate(image))

    return [
        ProductRead(
            id=product.id,
            category_id=product.category_id,
            name=product.name,
            slug=product.slug,
            description=product.description,
            brand=product.brand,
            gender_target=product.gender_target,
            occasion_tags=product.occasion_tags,
            variants=variants_by_product[product.id],
            images=images_by_product[product.id],
        )
        for product in products
    ]


async def list_products(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    search: str | None = None,
    category_id: UUID | None = None,
    occasion: str | None = None,
    size: str | None = None,
    min_price: Decimal | None = None,
    max_price: Decimal | None = None,
    in_stock: bool | None = None,
) -> tuple[list[ProductRead], int]:
    filters = [
        Product.is_active.is_(True),
        SellerAccount.status == "active",
    ]
    if search:
        term = f"%{search.strip()}%"
        filters.append(
            Product.name.ilike(term)
            | Product.brand.ilike(term)
            | Product.description.ilike(term)
        )
    if category_id:
        filters.append(Product.category_id == category_id)
    if occasion:
        filters.append(Product.occasion_tags.contains([occasion]))
    if any(value is not None for value in (size, min_price, max_price, in_stock)):
        variant_filters = [
            ProductVariant.product_id == Product.id,
            ProductVariant.is_active.is_(True),
        ]
        if size:
            variant_filters.append(ProductVariant.size.ilike(size))
        if min_price is not None:
            variant_filters.append(ProductVariant.price >= min_price)
        if max_price is not None:
            variant_filters.append(ProductVariant.price <= max_price)
        if in_stock is not None:
            stock_exists = (
                select(InventoryStock.id)
                .where(
                    InventoryStock.variant_id == ProductVariant.id,
                    InventoryStock.quantity_available > InventoryStock.quantity_reserved,
                )
                .exists()
            )
            variant_filters.append(stock_exists if in_stock else ~stock_exists)
        filters.append(select(ProductVariant.id).where(*variant_filters).exists())

    base = select(Product).join(SellerAccount, Product.seller_id == SellerAccount.id)
    count_result = await session.execute(
        select(func.count()).select_from(base.where(*filters).subquery())
    )
    total = count_result.scalar_one()

    result = await session.execute(
        base.where(*filters)
        .order_by(Product.created_at.desc(), Product.id.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    products = list(result.scalars().all())
    return await _hydrate_products(session, products), total


async def get_product_by_slug(
    session: AsyncSession, slug: str
) -> ProductRead | None:
    result = await session.execute(
        select(Product)
        .join(SellerAccount, Product.seller_id == SellerAccount.id)
        .where(
            Product.slug == slug,
            Product.is_active.is_(True),
            SellerAccount.status == "active",
        )
    )
    product = result.scalar_one_or_none()
    if product is None:
        return None
    hydrated = await _hydrate_products(session, [product])
    return hydrated[0]
