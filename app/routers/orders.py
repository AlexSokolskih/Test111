from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import get_db
from app.deps import get_settings
from app.models import Order
from app.schemas import OrderCreate, OrderRead
from app.services import DomainError, create_order, normalize_phone

router = APIRouter(tags=["Заказы"])


@router.post("/orders", response_model=OrderRead, status_code=201)
def place_order(
    payload: OrderCreate,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> Order:
    try:
        return create_order(db, payload, settings)
    except DomainError as error:
        raise HTTPException(status_code=error.status_code, detail=error.message) from error


@router.get("/orders/{public_id}", response_model=OrderRead)
def track_order(
    public_id: str,
    phone: str = Query(min_length=10, max_length=20),
    db: Session = Depends(get_db),
) -> Order:
    try:
        normalized = normalize_phone(phone)
    except DomainError as error:
        raise HTTPException(status_code=error.status_code, detail=error.message) from error

    order = db.scalar(select(Order).where(Order.public_id == public_id.upper()))
    if order is None or order.phone != normalized:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    return order
