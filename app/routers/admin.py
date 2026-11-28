from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_admin
from app.models import Category, Extra, Order, Product, ProductVariant
from app.schemas import (
    AdminOrderRead,
    ExtraRead,
    ExtraUpdate,
    OrderStatus,
    ProductCreate,
    ProductRead,
    ProductUpdate,
    StatusUpdate,
    VariantRead,
    VariantUpdate,
)
from app.services import DomainError, change_status, unique_slug

router = APIRouter(tags=["Админка"], dependencies=[Depends(require_admin)])


@router.get("/orders", response_model=list[AdminOrderRead])
def list_orders(
    status: OrderStatus | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[Order]:
    query = select(Order).order_by(Order.created_at.desc())
    if status is not None:
        query = query.where(Order.status == status)
    return list(db.scalars(query.limit(limit).offset(offset)).all())


@router.get("/orders/{order_id}", response_model=AdminOrderRead)
def get_order(order_id: int, db: Session = Depends(get_db)) -> Order:
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    return order


@router.patch("/orders/{order_id}", response_model=AdminOrderRead)
def update_order_status(
    order_id: int,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
) -> Order:
    order = db.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    try:
        change_status(order, payload.status)
    except DomainError as error:
        raise HTTPException(status_code=error.status_code, detail=error.message) from error
    db.commit()
    db.refresh(order)
    return order


@router.post("/products", response_model=ProductRead, status_code=201)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)) -> Product:
    category = db.get(Category, payload.category_id)
    if category is None:
        raise HTTPException(status_code=404, detail="Категория не найдена")
    product = Product(
        category_id=category.id,
        name=payload.name.strip(),
        slug=unique_slug(db, Product, payload.name),
        description=payload.description.strip(),
        image_url=payload.image_url,
        variants=[
            ProductVariant(name=variant.name.strip(), price=variant.price)
            for variant in payload.variants
        ],
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@router.patch("/products/{product_id}", response_model=ProductRead)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
) -> Product:
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Позиция не найдена")
    if payload.name is not None:
        product.name = payload.name.strip()
    if payload.description is not None:
        product.description = payload.description.strip()
    if payload.image_url is not None:
        product.image_url = payload.image_url
    if payload.is_available is not None:
        product.is_available = payload.is_available
    db.commit()
    db.refresh(product)
    return product


@router.patch("/variants/{variant_id}", response_model=VariantRead)
def update_variant(
    variant_id: int,
    payload: VariantUpdate,
    db: Session = Depends(get_db),
) -> ProductVariant:
    variant = db.get(ProductVariant, variant_id)
    if variant is None:
        raise HTTPException(status_code=404, detail="Размер не найден")
    if payload.price is not None:
        variant.price = payload.price
    if payload.is_available is not None:
        variant.is_available = payload.is_available
    db.commit()
    db.refresh(variant)
    return variant


@router.patch("/extras/{extra_id}", response_model=ExtraRead)
def update_extra(
    extra_id: int,
    payload: ExtraUpdate,
    db: Session = Depends(get_db),
) -> Extra:
    extra = db.get(Extra, extra_id)
    if extra is None:
        raise HTTPException(status_code=404, detail="Добавка не найдена")
    if payload.price is not None:
        extra.price = payload.price
    if payload.is_available is not None:
        extra.is_available = payload.is_available
    db.commit()
    db.refresh(extra)
    return extra
