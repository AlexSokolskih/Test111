# Пиццерия API

Бекенд сайта пиццерии: меню, оформление заказа и админка статусов. Цены хранятся целыми рублями. При первом запуске база заполняется меню.

Доставка стоит 300 ₽ и становится бесплатной от 1500 ₽. Самовывоз бесплатный.

## Запуск

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Документация запросов: http://127.0.0.1:8000/docs

Ключ админки по умолчанию: `dev-admin-key` (заголовок `X-Admin-Key`). Свои значения лежат в `.env.example`.

## Основные запросы

| Метод | Путь | Кто вызывает |
| --- | --- | --- |
| GET | `/api/menu` | сайт, витрина |
| POST | `/api/orders` | оформление заказа |
| GET | `/api/orders/{public_id}?phone=` | клиент смотрит статус |
| GET | `/api/admin/orders` | список заказов |
| PATCH | `/api/admin/orders/{id}` | смена статуса |
| POST | `/api/admin/products` | новая позиция |
| PATCH | `/api/admin/products/{id}` | наличие, название |
| PATCH | `/api/admin/variants/{id}` | цена размера |
| PATCH | `/api/admin/extras/{id}` | цена добавки |

Статусы заказа: `new` → `confirmed` → `cooking` → `ready` → `delivering` → `completed`. Отменить можно до завершения. Для самовывоза статус `delivering` недоступен: из `ready` заказ сразу переводят в `completed`.

Пример заказа:

```bash
curl -X POST http://127.0.0.1:8000/api/orders \
  -H 'Content-Type: application/json' \
  -d '{
    "customer_name": "Анна Иванова",
    "phone": "+7 999 123-45-67",
    "delivery_type": "delivery",
    "address": "ул. Ленина, 10, кв. 5",
    "items": [{"product_id": 1, "variant_id": 2, "quantity": 1, "extra_ids": [1]}]
  }'
```

Проверка:

```bash
pytest
```

Docker:

```bash
docker build -t pizzeria .
docker run --rm -p 8000:8000 -v pizzeria-data:/data pizzeria
```
