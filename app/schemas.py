from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field

STATUS_LABELS = {
    "new": "Новый",
    "confirmed": "Подтверждён",
    "cooking": "Готовится",
    "ready": "Готов",
    "delivering": "В пути",
    "completed": "Выполнен",
    "cancelled": "Отменён",
}

OrderStatus = Literal[
    "new",
    "confirmed",
    "cooking",
    "ready",
    "delivering",
    "completed",
    "cancelled",
]
DeliveryType = Literal["delivery", "pickup"]


class VariantRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price: int
    is_available: bool


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    description: str
    image_url: str | None
    is_available: bool
    variants: list[VariantRead]


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    products: list[ProductRead]


class ExtraRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price: int
    is_available: bool


class MenuRead(BaseModel):
    categories: list[CategoryRead]
    extras: list[ExtraRead]


class OrderItemIn(BaseModel):
    product_id: int
    variant_id: int
    quantity: int = Field(ge=1, le=20)
    extra_ids: list[int] = Field(default_factory=list, max_length=10)


class OrderCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=80)
    phone: str = Field(min_length=10, max_length=20)
    delivery_type: DeliveryType
    address: str | None = Field(default=None, max_length=300)
    comment: str | None = Field(default=None, max_length=500)
    items: list[OrderItemIn] = Field(min_length=1, max_length=30)

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "customer_name": "Анна Иванова",
                "phone": "+7 999 123-45-67",
                "delivery_type": "delivery",
                "address": "ул. Ленина, 10, кв. 5",
                "comment": "Домофон не работает",
                "items": [
                    {
                        "product_id": 1,
                        "variant_id": 2,
                        "quantity": 1,
                        "extra_ids": [1],
                    }
                ],
            }
        }
    )


class OrderItemExtraRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    price: int


class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_name: str
    variant_name: str
    unit_price: int
    quantity: int
    line_total: int
    extras: list[OrderItemExtraRead]


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    public_id: str
    customer_name: str
    phone: str
    delivery_type: DeliveryType
    address: str | None
    comment: str | None
    status: OrderStatus
    subtotal: int
    delivery_fee: int
    total: int
    created_at: datetime
    items: list[OrderItemRead]

    @computed_field
    @property
    def status_label(self) -> str:
        return STATUS_LABELS[self.status]


class AdminOrderRead(OrderRead):
    id: int


class StatusUpdate(BaseModel):
    status: OrderStatus


class VariantCreate(BaseModel):
    name: str = Field(min_length=1, max_length=40)
    price: int = Field(ge=0)


class ProductCreate(BaseModel):
    category_id: int
    name: str = Field(min_length=2, max_length=120)
    description: str = Field(default="", max_length=1000)
    image_url: str | None = Field(default=None, max_length=300)
    variants: list[VariantCreate] = Field(min_length=1, max_length=6)


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    image_url: str | None = Field(default=None, max_length=300)
    is_available: bool | None = None


class VariantUpdate(BaseModel):
    price: int | None = Field(default=None, ge=0)
    is_available: bool | None = None


class ExtraUpdate(BaseModel):
    price: int | None = Field(default=None, ge=0)
    is_available: bool | None = None
