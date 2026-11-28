import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Category, Extra, Order, OrderItem, OrderItemExtra, Product, ProductVariant
from app.schemas import OrderCreate, OrderStatus

_TRANSLIT = str.maketrans(
    {
        "а": "a",
        "б": "b",
        "в": "v",
        "г": "g",
        "д": "d",
        "е": "e",
        "ё": "e",
        "ж": "zh",
        "з": "z",
        "и": "i",
        "й": "y",
        "к": "k",
        "л": "l",
        "м": "m",
        "н": "n",
        "о": "o",
        "п": "p",
        "р": "r",
        "с": "s",
        "т": "t",
        "у": "u",
        "ф": "f",
        "х": "h",
        "ц": "ts",
        "ч": "ch",
        "ш": "sh",
        "щ": "sch",
        "ъ": "",
        "ы": "y",
        "ь": "",
        "э": "e",
        "ю": "yu",
        "я": "ya",
    }
)

_TRANSITIONS: dict[str, set[str]] = {
    "new": {"confirmed", "cancelled"},
    "confirmed": {"cooking", "cancelled"},
    "cooking": {"ready", "cancelled"},
    "ready": {"delivering", "completed", "cancelled"},
    "delivering": {"completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}


class DomainError(Exception):
    def __init__(self, message: str, status_code: int = 400) -> None:
        self.message = message
        self.status_code = status_code
        super().__init__(message)


def slugify(value: str) -> str:
    text = value.strip().lower().translate(_TRANSLIT)
    chars: list[str] = []
    previous_dash = False
    for char in text:
        if char.isalnum():
            chars.append(char)
            previous_dash = False
        elif not previous_dash:
            chars.append("-")
            previous_dash = True
    return "".join(chars).strip("-") or "item"


def unique_slug(db: Session, model: type[Category] | type[Product], source: str) -> str:
    base = slugify(source)
    slug = base
    number = 2
    while db.scalar(select(model).where(model.slug == slug)) is not None:
        slug = f"{base}-{number}"
        number += 1
    return slug


def normalize_phone(phone: str) -> str:
    digits = "".join(char for char in phone if char.isdigit())
    if len(digits) == 11 and digits.startswith("8"):
        digits = "7" + digits[1:]
    if len(digits) == 10:
        digits = "7" + digits
    if len(digits) != 11 or not digits.startswith("7"):
        raise DomainError("Укажите российский номер телефона", 422)
    return f"+{digits}"


def _new_public_id(db: Session) -> str:
    for _ in range(5):
        public_id = secrets.token_hex(4).upper()
        exists = db.scalar(select(Order).where(Order.public_id == public_id))
        if exists is None:
            return public_id
    raise DomainError("Не удалось создать номер заказа", 500)


def create_order(db: Session, payload: OrderCreate, settings: Settings) -> Order:
    phone = normalize_phone(payload.phone)
    address = (payload.address or "").strip() or None
    if payload.delivery_type == "delivery" and address is None:
        raise DomainError("Для доставки нужен адрес", 422)

    items: list[OrderItem] = []
    subtotal = 0
    for raw in payload.items:
        product = db.get(Product, raw.product_id)
        if product is None:
            raise DomainError(f"Позиция {raw.product_id} не найдена", 404)
        if not product.is_available:
            raise DomainError(f"«{product.name}» сейчас нет в наличии")

        variant = db.get(ProductVariant, raw.variant_id)
        if variant is None or variant.product_id != product.id:
            raise DomainError(f"Размер для «{product.name}» не найден", 404)
        if not variant.is_available:
            raise DomainError(f"Размер «{variant.name}» для «{product.name}» недоступен")

        extras: list[OrderItemExtra] = []
        extra_sum = 0
        if raw.extra_ids:
            if product.category.slug != "pizza":
                raise DomainError("Добавки можно выбрать только к пицце")
            unique_ids = list(dict.fromkeys(raw.extra_ids))
            found = db.scalars(select(Extra).where(Extra.id.in_(unique_ids))).all()
            by_id = {extra.id: extra for extra in found}
            missing = [extra_id for extra_id in unique_ids if extra_id not in by_id]
            if missing:
                raise DomainError("Одна из добавок не найдена", 404)
            for extra_id in unique_ids:
                extra = by_id[extra_id]
                if not extra.is_available:
                    raise DomainError(f"Добавка «{extra.name}» недоступна")
                extras.append(OrderItemExtra(name=extra.name, price=extra.price))
                extra_sum += extra.price

        unit_price = variant.price + extra_sum
        line_total = unit_price * raw.quantity
        subtotal += line_total
        items.append(
            OrderItem(
                product_name=product.name,
                variant_name=variant.name,
                unit_price=unit_price,
                quantity=raw.quantity,
                line_total=line_total,
                extras=extras,
            )
        )

    delivery_fee = 0
    if payload.delivery_type == "delivery" and subtotal < settings.free_delivery_from:
        delivery_fee = settings.delivery_fee

    order = Order(
        public_id=_new_public_id(db),
        customer_name=payload.customer_name.strip(),
        phone=phone,
        delivery_type=payload.delivery_type,
        address=address,
        comment=(payload.comment or "").strip() or None,
        status="new",
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        total=subtotal + delivery_fee,
        items=items,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def change_status(order: Order, status: OrderStatus) -> None:
    if status == order.status:
        return
    allowed = _TRANSITIONS[order.status]
    if status not in allowed:
        raise DomainError(
            f"Нельзя перевести заказ из статуса «{order.status}» в «{status}»",
            409,
        )
    if order.delivery_type == "pickup" and status == "delivering":
        raise DomainError("Самовывоз не бывает «в пути»", 409)
    order.status = status
