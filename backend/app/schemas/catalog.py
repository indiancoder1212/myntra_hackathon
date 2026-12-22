"""Pydantic schemas for the public product catalog API."""
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    parent_id: UUID | None
    name: str
    slug: str


class ProductVariantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sku: str
    size: str | None
    color: str | None
    price: Decimal
    currency: str


class ProductImageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    image_url: str
    alt_text: str | None
    is_primary: bool
    sort_order: int


class ProductRead(BaseModel):
    id: UUID
    category_id: UUID | None
    name: str
    slug: str
    description: str | None
    brand: str | None
    gender_target: str | None
    occasion_tags: list[str]
    variants: list[ProductVariantRead] = Field(default_factory=list)
    images: list[ProductImageRead] = Field(default_factory=list)


class ProductPage(BaseModel):
    items: list[ProductRead]
    page: int
    page_size: int
    total: int
    pages: int
