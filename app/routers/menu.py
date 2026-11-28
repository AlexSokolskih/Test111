from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import Category, Extra, Product
from app.schemas import MenuRead

router = APIRouter(tags=["Меню"])


@router.get("/menu", response_model=MenuRead)
def get_menu(db: Session = Depends(get_db)) -> MenuRead:
    categories = db.scalars(
        select(Category)
        .order_by(Category.sort_order)
        .options(selectinload(Category.products).selectinload(Product.variants))
    ).all()
    extras = db.scalars(select(Extra).order_by(Extra.id)).all()
    return MenuRead(categories=list(categories), extras=list(extras))
