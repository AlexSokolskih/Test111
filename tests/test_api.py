import pytest
from fastapi.testclient import TestClient

from app.main import create_app

ADMIN = {"X-Admin-Key": "test-key"}


@pytest.fixture
def client(tmp_path):
    application = create_app(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        admin_api_key="test-key",
    )
    with TestClient(application) as test_client:
        yield test_client


def _pizza(menu: dict) -> dict:
    category = next(item for item in menu["categories"] if item["slug"] == "pizza")
    return category["products"][0]


def _order_payload(menu: dict, quantity: int = 1, delivery_type: str = "delivery") -> dict:
    pizza = _pizza(menu)
    extra = menu["extras"][0]
    payload = {
        "customer_name": "Анна Иванова",
        "phone": "8 (999) 123-45-67",
        "delivery_type": delivery_type,
        "comment": "Позвоните у подъезда",
        "items": [
            {
                "product_id": pizza["id"],
                "variant_id": pizza["variants"][0]["id"],
                "quantity": quantity,
                "extra_ids": [extra["id"]],
            }
        ],
    }
    if delivery_type == "delivery":
        payload["address"] = "ул. Ленина, 10, кв. 5"
    return payload


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_menu_contains_seeded_pizzeria(client: TestClient) -> None:
    response = client.get("/api/menu")
    assert response.status_code == 200
    body = response.json()
    names = [category["name"] for category in body["categories"]]
    assert names == ["Пицца", "Закуски", "Напитки", "Десерты"]
    pizza = _pizza(body)
    assert pizza["name"] == "Маргарита"
    assert [variant["price"] for variant in pizza["variants"]] == [449, 599, 749]
    assert body["extras"][0]["name"] == "Дополнительный сыр"


def test_delivery_order_adds_fee_and_can_be_tracked(client: TestClient) -> None:
    menu = client.get("/api/menu").json()
    response = client.post("/api/orders", json=_order_payload(menu))
    assert response.status_code == 201
    order = response.json()

    pizza = _pizza(menu)
    extra = menu["extras"][0]
    unit = pizza["variants"][0]["price"] + extra["price"]
    assert order["subtotal"] == unit
    assert order["delivery_fee"] == 300
    assert order["total"] == unit + 300
    assert order["status"] == "new"
    assert order["status_label"] == "Новый"
    assert order["phone"] == "+79991234567"
    assert order["items"][0]["extras"][0]["name"] == extra["name"]

    tracked = client.get("/api/orders/" + order["public_id"], params={"phone": "+7 999 123-45-67"})
    assert tracked.status_code == 200
    assert tracked.json()["public_id"] == order["public_id"]

    hidden = client.get("/api/orders/" + order["public_id"], params={"phone": "+79990000000"})
    assert hidden.status_code == 404


def test_free_delivery_over_threshold(client: TestClient) -> None:
    menu = client.get("/api/menu").json()
    response = client.post("/api/orders", json=_order_payload(menu, quantity=4))
    assert response.status_code == 201
    order = response.json()
    assert order["subtotal"] >= 1500
    assert order["delivery_fee"] == 0
    assert order["total"] == order["subtotal"]


def test_delivery_requires_address_and_pickup_is_free(client: TestClient) -> None:
    menu = client.get("/api/menu").json()
    missing_address = _order_payload(menu)
    missing_address["address"] = "   "
    rejected = client.post("/api/orders", json=missing_address)
    assert rejected.status_code == 422

    pickup = client.post("/api/orders", json=_order_payload(menu, delivery_type="pickup"))
    assert pickup.status_code == 201
    assert pickup.json()["delivery_fee"] == 0


def test_rejects_bad_phone_unknown_variant_and_extras_on_drink(client: TestClient) -> None:
    menu = client.get("/api/menu").json()
    bad_phone = _order_payload(menu)
    bad_phone["phone"] = "123"
    assert client.post("/api/orders", json=bad_phone).status_code == 422

    bad_variant = _order_payload(menu)
    bad_variant["items"][0]["variant_id"] = 99999
    assert client.post("/api/orders", json=bad_variant).status_code == 404

    drink = next(item for item in menu["categories"] if item["slug"] == "drinks")["products"][0]
    drink_order = _order_payload(menu)
    drink_order["items"] = [
        {
            "product_id": drink["id"],
            "variant_id": drink["variants"][0]["id"],
            "quantity": 1,
            "extra_ids": [menu["extras"][0]["id"]],
        }
    ]
    response = client.post("/api/orders", json=drink_order)
    assert response.status_code == 400
    assert "пицц" in response.json()["detail"]


def test_unavailable_product_cannot_be_ordered(client: TestClient) -> None:
    menu = client.get("/api/menu").json()
    pizza = _pizza(menu)
    updated = client.patch(
        f"/api/admin/products/{pizza['id']}",
        json={"is_available": False},
        headers=ADMIN,
    )
    assert updated.status_code == 200
    assert updated.json()["is_available"] is False

    rejected = client.post("/api/orders", json=_order_payload(menu))
    assert rejected.status_code == 400


def test_admin_moves_order_through_statuses(client: TestClient) -> None:
    menu = client.get("/api/menu").json()
    created = client.post("/api/orders", json=_order_payload(menu)).json()
    orders = client.get("/api/admin/orders", headers=ADMIN)
    assert orders.status_code == 200
    order_id = next(item["id"] for item in orders.json() if item["public_id"] == created["public_id"])

    forbidden = client.get("/api/admin/orders")
    assert forbidden.status_code == 401

    for status in ("confirmed", "cooking", "ready", "delivering", "completed"):
        response = client.patch(
            f"/api/admin/orders/{order_id}",
            json={"status": status},
            headers=ADMIN,
        )
        assert response.status_code == 200
        assert response.json()["status"] == status

    illegal = client.patch(
        f"/api/admin/orders/{order_id}",
        json={"status": "cooking"},
        headers=ADMIN,
    )
    assert illegal.status_code == 409


def test_pickup_cannot_be_marked_delivering(client: TestClient) -> None:
    menu = client.get("/api/menu").json()
    client.post("/api/orders", json=_order_payload(menu, delivery_type="pickup"))
    order_id = client.get("/api/admin/orders", headers=ADMIN).json()[0]["id"]
    for status in ("confirmed", "cooking", "ready"):
        assert (
            client.patch(
                f"/api/admin/orders/{order_id}",
                json={"status": status},
                headers=ADMIN,
            ).status_code
            == 200
        )
    rejected = client.patch(
        f"/api/admin/orders/{order_id}",
        json={"status": "delivering"},
        headers=ADMIN,
    )
    assert rejected.status_code == 409


def test_admin_can_add_product_and_change_price(client: TestClient) -> None:
    category_id = client.get("/api/menu").json()["categories"][0]["id"]
    created = client.post(
        "/api/admin/products",
        headers=ADMIN,
        json={
            "category_id": category_id,
            "name": "Карбонара",
            "description": "Бекон, яйцо и пармезан",
            "variants": [{"name": "30 см", "price": 780}],
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body["slug"] == "karbonara"
    variant_id = body["variants"][0]["id"]

    priced = client.patch(
        f"/api/admin/variants/{variant_id}",
        headers=ADMIN,
        json={"price": 810},
    )
    assert priced.status_code == 200
    assert priced.json()["price"] == 810
