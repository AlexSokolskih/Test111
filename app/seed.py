from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Category, Extra, Product, ProductVariant
from app.services import unique_slug

# Цены в рублях: для пиццы три размера — 25, 30 и 35 см.
PIZZAS: list[tuple[str, str, tuple[int, int, int]]] = [
    ("Маргарита", "Томатный соус, моцарелла и свежий базилик", (449, 599, 749)),
    ("Пепперони", "Томатный соус, моцарелла и пикантная пепперони", (529, 699, 849)),
    ("Четыре сыра", "Моцарелла, пармезан, дорблю и чеддер", (559, 729, 889)),
    ("Гавайская", "Томатный соус, ветчина, ананас и моцарелла", (519, 689, 839)),
    ("Мясная", "Бекон, ветчина, пепперони и говядина", (579, 759, 929)),
    ("Ветчина и грибы", "Ветчина, шампиньоны и моцарелла", (539, 709, 869)),
    ("Барбекю", "Соус барбекю, курица, бекон и красный лук", (569, 739, 899)),
    ("Диабло", "Острый соус, пепперони, халапеньо и лук", (549, 719, 879)),
]

SNACKS: list[tuple[str, str, int]] = [
    ("Картофель по-деревенски", "Запечённый картофель с чесночным соусом", 249),
    ("Куриные крылышки", "Восемь крыльев в соусе барбекю", 399),
    ("Чесночные хлебцы", "Горячие хлебцы с сыром и чесноком", 199),
]

DRINKS: list[tuple[str, str, str, int]] = [
    ("Кола", "0.5 л", "Газированный напиток", 149),
    ("Апельсиновый сок", "0.3 л", "Сок прямого отжима", 129),
    ("Вода", "0.5 л", "Негазированная питьевая вода", 99),
    ("Морс", "0.5 л", "Клюквенный морс", 159),
]

DESSERTS: list[tuple[str, str, int]] = [
    ("Чизкейк", "Классический чизкейк с ягодным соусом", 249),
    ("Брауни", "Шоколадный брауни с грецким орехом", 219),
]

EXTRAS: list[tuple[str, int]] = [
    ("Дополнительный сыр", 90),
    ("Бекон", 120),
    ("Грибы", 70),
    ("Оливки", 70),
    ("Халапеньо", 60),
    ("Ананас", 70),
]


def _add_product(
    db: Session,
    category: Category,
    name: str,
    description: str,
    variants: list[tuple[str, int]],
    sort_order: int,
) -> None:
    product = Product(
        category=category,
        name=name,
        slug=unique_slug(db, Product, name),
        description=description,
        is_available=True,
        sort_order=sort_order,
        variants=[ProductVariant(name=label, price=price) for label, price in variants],
    )
    db.add(product)


def seed_if_empty(db: Session) -> None:
    if db.scalar(select(Category.id).limit(1)) is not None:
        return

    categories = {
        "pizza": Category(name="Пицца", slug="pizza", sort_order=1),
        "snacks": Category(name="Закуски", slug="snacks", sort_order=2),
        "drinks": Category(name="Напитки", slug="drinks", sort_order=3),
        "desserts": Category(name="Десерты", slug="desserts", sort_order=4),
    }
    db.add_all(categories.values())
    db.flush()

    for index, (name, description, prices) in enumerate(PIZZAS, start=1):
        _add_product(
            db,
            categories["pizza"],
            name,
            description,
            [("25 см", prices[0]), ("30 см", prices[1]), ("35 см", prices[2])],
            index,
        )
    for index, (name, description, price) in enumerate(SNACKS, start=1):
        _add_product(db, categories["snacks"], name, description, [("порция", price)], index)
    for index, (name, volume, description, price) in enumerate(DRINKS, start=1):
        _add_product(db, categories["drinks"], name, description, [(volume, price)], index)
    for index, (name, description, price) in enumerate(DESSERTS, start=1):
        _add_product(db, categories["desserts"], name, description, [("порция", price)], index)

    db.add_all(Extra(name=name, price=price) for name, price in EXTRAS)
    db.commit()
