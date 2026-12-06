# Food delivery logistics — two microservices

Educational system (topic 1): **Django** core + **Flask** logistics pricing microservice.
Separation of responsibilities: Django stores data (orders, courier types, admin);
Flask only calculates delivery prices; they talk over **HTTP/JSON** on different ports.

Simple by design: **YAGNI** (no extra features) and **KISS** (small modules, no
if-elif chains, no frameworks beyond Django/Flask/`requests`).

## Requirements

- [UV](https://docs.astral.sh/uv/) (`uv sync` creates `.venv`, Python >= 3.12)

## Run

```powershell
uv sync

uv run flask --app flask_service.app run --port 5000

uv run python django_service/manage.py migrate
uv run python django_service/manage.py createsuperuser
uv run python django_service/manage.py runserver 8000
```

Admin: <http://127.0.0.1:8000/admin/>

Create courier types first (codes must match Flask tariffs; human name is free):

```python
from orders.models import DeliveryType

DeliveryType.objects.create(code="foot", name="Foot courier")
DeliveryType.objects.create(code="car", name="Car courier")
DeliveryType.objects.create(code="express", name="Express courier")
```

or via admin → *Delivery types*. Then create an order in admin; on save Django
calls Flask, stores `price`, sets `status=calculated`, and shows a message.
If Flask is down / returns garbage, the order is saved with `status=error`
and a clear admin message — Django never crashes because of Flask.

### Configuration (environment variables)

| Variable | Service | Default |
|---|---|---|
| `FLASK_SERVICE_URL` | Django | `http://127.0.0.1:5000` |
| `FLASK_TIMEOUT_SECONDS` | Django | `5` |
| `DJANGO_SECRET_KEY` | Django | insecure dev key |
| `DJANGO_DEBUG` | Django | `1` |
| `DJANGO_ALLOWED_HOSTS` | Django | `*` |
| `DJANGO_DB_PATH` | Django | `django_service/db.sqlite3` |

## API contract: Flask `POST /calculate-price`

Single endpoint. Content-Type `application/json`.

**Request** (both fields required):

```json
{ "distance_km": 5.2, "delivery_type": "car" }
```

- `distance_km`: number, finite, `>= 0`
- `delivery_type`: string, one of `foot` | `car` | `express`

**Success — `200 OK`:**

```json
{ "price": 360.0, "currency": "RUB" }
```

**Errors — `400 Bad Request`** (invalid data / unknown delivery type), JSON body:

```json
{ "error": "human-readable reason" }
```

**Errors — `500 Internal Server Error`:** `{"error": "internal server error"}`

Why `POST`: the input is a structured body and semantically it's "compute this",
not fetching an existing resource; responses should not be cached as plain GETs.
Django must use timeouts + handle HTTP/JSON errors (Flask may be unavailable).

### Tariffs (OOP + polymorphism)

Abstract base `Delivery` (`abc.ABC`) with abstract `calculate_price(distance_km)`;
string type → class via registry `DELIVERY_TYPES`, no `if-elif`. Prices are
`Decimal`, rounded to 0.01, currency `RUB`. Educational numbers, change in
`flask_service/delivery.py` only:

| type | class | formula |
|---|---|---|
| `foot` | `FootCourier` | fixed **200** |
| `car` | `CarCourier` | **100 + 50 × km** |
| `express` | `ExpressCourier(CarCourier)` | **(100 + 50 × km) × 1.5** |

**Open/Closed:** a new tariff = one new `Delivery` subclass + one registry entry;
callers and the HTTP endpoint don't change. Example with `distance_km=5.2`:
foot `200.00`, car `360.00`, express `540.00`.

### Interactive demo page

With Flask running, open <http://127.0.0.1:5000/> in a browser: a minimal form
(**distance + delivery type** → *Calculate*) calls the real `POST /calculate-price`
and shows raw request/response JSON, lists registered tariffs. `POST
/calculate-price` contract is unchanged. `GET /` is separate from the API.

### Manual contract check (before Django integration)

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:5000/calculate-price `
  -ContentType application/json `
  -Body '{"distance_km": 5.2, "delivery_type": "car"}'
```

```bash
curl -s -X POST http://127.0.0.1:5000/calculate-price \
  -H "Content-Type: application/json" \
  -d '{"distance_km": 5.2, "delivery_type": "car"}'
```

## Project layout

```
pyproject.toml                  # single UV project, shared venv
flask_service/
  app.py                        # HTTP endpoint + validation
  demo.py
  templates/demo.html
  delivery.py                   # Delivery ABC, 3 subclasses, registry
django_service/
  manage.py
  django_service/settings.py    # incl. FLASK_SERVICE_URL / timeout
  django_service/urls.py
  orders/
    models.py                   # DeliveryType, Order
    admin.py                    # admin registration; order save -> Flask
    services.py                 # HTTP client + apply_pricing
```

## Models (ER)

```mermaid
erDiagram
    DELIVERY_TYPE ||--o{ ORDER : "used by"
    DELIVERY_TYPE {
        int id PK
        string code UK
        string name
    }
    ORDER {
        int id PK
        string address
        decimal distance_km
        int delivery_type_id FK
        string status
        decimal price "nullable, filled after Flask"
        datetime created_at
    }
```

`Order.status`: `new` → `calculated` | `error`.

## Flow (sequence)

```mermaid
sequenceDiagram
    actor User
    participant Django
    participant Flask
    User->>Django: create order (admin)
    Django->>Flask: POST /calculate-price {distance_km, delivery_type}
    alt Flask OK
        Flask-->>Django: 200 {price, currency}
        Django->>Django: price=..., status=calculated
    else network error / bad response
        Django->>Django: price=null, status=error
        Django-->>User: clear error message
    end
    Django->>Django: save order
    Django-->>User: order saved + message
```

## Documentation

- `docs/referat.docs` — **единый** файл реферата (Markdown-форматирование):
  концепция микросервисов; ООП и полиморфизм; протокол HTTP и JSON; введение,
  заключение, список литературы; приложения 1–8 — сценарий защиты,
  Open/Closed-пример, соответствие требованиям, структура/запуск/тесты,
  **ER-диаграмма**, **диаграмма последовательности**, примеры запрос/ответ API,
  скриншоты. Отрендеренные PNG: `docs/er-diagram.png`,
  `docs/sequence-diagram.png`; PDF: `docs/referat.pdf`.
- `docs/screenshots/` — скриншоты админки (вход, главная, типы курьеров,
  список заказов, форма создания заказа, заказ с рассчитанной ценой).

## Theory notes

- **Microservices vs monolith:** Flask-as-calculator isolates fast-changing
  tariff rules; Django stays a thin core. Costs: network latency, HTTP error
  handling, JSON contract agreement, harder debugging; Flask down must not take
  Django down → timeouts + error status. See README contract above.
- **Polymorphism:** shared interface, different behavior per subclass, registry
  instead of type checks → Open/Closed; `Delivery` ABC cannot be instantiated.
- **HTTP/JSON:** `POST` + JSON; `200` success, `400` invalid/unknown, `500`
  server error; Django `requests.post(..., json=..., timeout=...)`.
