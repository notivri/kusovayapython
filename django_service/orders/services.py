from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

import requests
from django.conf import settings

from .models import Order

CALCULATE_PRICE_PATH = "/calculate-price"
MONEY_QUANTUM = Decimal("0.01")
MAX_PRICE = Decimal("99999999.99")


@dataclass
class PricingResult:
    ok: bool
    price: Decimal | None = None
    currency: str | None = None
    error: str | None = None


def _service_url() -> str:
    return settings.FLASK_SERVICE_URL.rstrip("/") + CALCULATE_PRICE_PATH


def _extract_price(data: object) -> Decimal | None:
    if not isinstance(data, dict):
        return None
    raw = data.get("price")
    if isinstance(raw, bool) or raw is None:
        return None
    try:
        price = Decimal(str(raw))
    except (InvalidOperation, ValueError):
        return None
    if not price.is_finite() or price < 0:
        return None
    try:
        price = price.quantize(MONEY_QUANTUM)
    except InvalidOperation:
        return None
    if price > MAX_PRICE:
        return None
    return price


def _error_detail(response: requests.Response) -> str:
    try:
        data = response.json()
    except ValueError:
        return response.text.strip()[:200]
    if isinstance(data, dict) and data.get("error"):
        return str(data["error"])
    return response.text.strip()[:200]


def calculate_price(distance_km: Decimal, delivery_type_code: str) -> PricingResult:
    url = _service_url()
    payload = {"distance_km": float(distance_km), "delivery_type": delivery_type_code}
    try:
        response = requests.post(url, json=payload, timeout=settings.FLASK_TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        return PricingResult(ok=False, error=f"Flask service unreachable: {exc}")

    if response.status_code != 200:
        detail = _error_detail(response)
        return PricingResult(
            ok=False,
            error=f"Flask returned HTTP {response.status_code}" + (f": {detail}" if detail else ""),
        )

    try:
        data = response.json()
    except ValueError:
        return PricingResult(ok=False, error="Flask returned invalid JSON")

    price = _extract_price(data)
    if price is None:
        return PricingResult(ok=False, error="Flask response has no valid 'price'")

    currency = data.get("currency") if isinstance(data, dict) else None
    if not isinstance(currency, str) or not currency:
        return PricingResult(ok=False, error="Flask response has no valid 'currency'")

    return PricingResult(ok=True, price=price, currency=currency)


def apply_pricing(order: Order) -> PricingResult:
    result = calculate_price(order.distance_km, order.delivery_type.code)
    if result.ok:
        order.price = result.price
        order.currency = result.currency
        order.status = Order.Status.CALCULATED
    else:
        order.price = None
        order.currency = None
        order.status = Order.Status.ERROR
    return result
