"""
Creator Agent Server — Product API Routes.

CRUD operations for managing products (SaaS ideas being built).
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.product import Product, ProductStatus
from app.schemas.api import (
    ProductCreate,
    ProductListResponse,
    ProductResponse,
    ProductUpdate,
)

router = APIRouter(prefix="/products", tags=["products"])


@router.post(
    "",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new product from an idea",
)
async def create_product(
    payload: ProductCreate,
    db: AsyncSession = Depends(get_db),
) -> Product:
    """Start a new product — this is the entry point for every SaaS idea."""
    product = Product(
        name=payload.name,
        description=payload.description,
        status=ProductStatus.IDEA,
        preferred_model=payload.preferred_model,
    )
    db.add(product)
    await db.flush()
    await db.refresh(product)
    return product


@router.get(
    "",
    response_model=ProductListResponse,
    summary="List all products",
)
async def list_products(
    status_filter: ProductStatus | None = None,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """List all products, optionally filtered by status."""
    query = select(Product).order_by(Product.priority.desc(), Product.created_at.desc())

    if status_filter:
        query = query.where(Product.status == status_filter)

    result = await db.execute(query)
    products = list(result.scalars().all())

    return {"products": products, "total": len(products)}


@router.get(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Get a specific product",
)
async def get_product(
    product_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> Product:
    """Retrieve full details of a specific product."""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    return product


@router.patch(
    "/{product_id}",
    response_model=ProductResponse,
    summary="Update a product",
)
async def update_product(
    product_id: uuid.UUID,
    payload: ProductUpdate,
    db: AsyncSession = Depends(get_db),
) -> Product:
    """Update product details, status, or configuration."""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(product, field, value)

    await db.flush()
    await db.refresh(product)
    return product


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Archive a product",
)
async def delete_product(
    product_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    """Archive (soft-delete) a product."""
    result = await db.execute(select(Product).where(Product.id == product_id))
    product = result.scalar_one_or_none()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    product.status = ProductStatus.ARCHIVED
    await db.flush()
