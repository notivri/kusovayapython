from decimal import Decimal
from unittest import mock

import pytest
import requests
from django.contrib.auth import get_user_model
from django.contrib.messages import get_messages
from django.db import IntegrityError
from django.test import Client, override_settings
from orders.models import DeliveryType, Order
from orders.services import apply_pricing, calculate_price

pytestmark = pytest.mark.django_db

FLASK = override_settings(FLASK_SERVICE_URL="http://flask.test", FLASK_TIMEOUT_SECONDS=1)


def make_order(code="car", **kw):
    dt, _ = DeliveryType.objects.get_or_create(code=code, defaults={"name": code.title()})
    kw.setdefault("address", "Test street 1")
    kw.setdefault("distance_km", Decimal("5.2"))
    return Order(delivery_type=dt, **kw)


def mock_response(status=200, json_data=None, text="", json_raises=False):
    r = mock.Mock()
    r.status_code = status
    r.text = text
    if json_raises:
        r.json.side_effect = ValueError("no json")
    else:
        r.json.return_value = json_data
    return r


def test_delivery_type_str_and_unique_code():
    dt = DeliveryType.objects.create(code="car", name="Car courier")
    assert str(dt) == "Car courier (car)"
    with pytest.raises(IntegrityError):
        DeliveryType.objects.create(code="car", name="Dup")


def test_order_defaults():
    order = make_order()
    order.save()
    assert order.status == Order.Status.NEW
    assert order.price is None
    assert order.created_at is not None


def test_order_status_choices():
    assert set(Order.Status.values) == {"new", "calculated", "error"}


@FLASK
def test_calculate_price_builds_request_and_reads_response():
    good = mock_response(json_data={"price": "360.00", "currency": "RUB"})
    with mock.patch("orders.services.requests.post", return_value=good) as post:
        result = calculate_price(Decimal("5.2"), "car")
    assert result.ok and result.price == Decimal("360.00") and result.currency == "RUB"
    args, kwargs = post.call_args
    assert args[0] == "http://flask.test/calculate-price"
    assert kwargs["json"] == {"distance_km": 5.2, "delivery_type": "car"}
    assert kwargs["timeout"] == 1


@FLASK
def test_url_trailing_slash_stripped():
    good = mock_response(json_data={"price": 100, "currency": "RUB"})
    with (
        override_settings(FLASK_SERVICE_URL="http://flask.test/"),
        mock.patch("orders.services.requests.post", return_value=good) as post,
    ):
        calculate_price(Decimal(1), "car")
    assert post.call_args[0][0] == "http://flask.test/calculate-price"


@FLASK
@pytest.mark.parametrize(
    "response",
    [
        mock_response(status=500, text="boom"),
        mock_response(status=400, json_data={"error": "unknown delivery type"}),
        mock_response(json_raises=True, text="<html>"),
        mock_response(json_data={"currency": "RUB"}),
        mock_response(json_data={"price": "cheap", "currency": "RUB"}),
        mock_response(json_data={"price": True, "currency": "RUB"}),
        mock_response(json_data={"price": -1, "currency": "RUB"}),
        mock_response(json_data={"price": None, "currency": "RUB"}),
        mock_response(json_data={"price": 100}),
        mock_response(json_data={"price": 100, "currency": ""}),
        mock_response(json_data={"price": 1e30, "currency": "RUB"}),
        mock_response(json_data={"price": 10**30, "currency": "RUB"}),
        mock_response(json_data={"price": "1e999", "currency": "RUB"}),
        mock_response(json_data={"price": 99999999.999, "currency": "RUB"}),
        mock_response(json_data=[1, 2]),
    ],
)
def test_calculate_price_fails_closed_on_bad_flask_responses(response):
    with mock.patch("orders.services.requests.post", return_value=response):
        result = calculate_price(Decimal("5.2"), "car")
    assert not result.ok and result.error and result.price is None


@FLASK
def test_calculate_price_network_error_fails_closed():
    with mock.patch("orders.services.requests.post", side_effect=requests.Timeout("slow")):
        result = calculate_price(Decimal("5.2"), "car")
    assert not result.ok and "unreachable" in result.error

    with mock.patch(
        "orders.services.requests.post", side_effect=requests.ConnectionError("refused")
    ):
        result = calculate_price(Decimal("5.2"), "car")
    assert not result.ok


@FLASK
def test_apply_pricing_success():
    order = make_order()
    good = mock_response(json_data={"price": 360.0, "currency": "RUB"})
    with mock.patch("orders.services.requests.post", return_value=good):
        result = apply_pricing(order)
    assert result.ok
    assert order.price == Decimal("360.00")
    assert order.currency == "RUB"
    assert order.status == Order.Status.CALCULATED


@FLASK
def test_apply_pricing_failure_marks_error_and_clears_price():
    order = make_order(price=Decimal("999.00"))
    with mock.patch("orders.services.requests.post", side_effect=requests.ConnectionError("down")):
        result = apply_pricing(order)
    assert not result.ok
    assert order.price is None
    assert order.currency is None
    assert order.status == Order.Status.ERROR


def test_admin_order_creation_calls_flask_and_saves():
    admin = get_user_model().objects.create_superuser("admin", password="pw")
    dt = DeliveryType.objects.create(code="car", name="Car courier")

    client = Client()
    client.force_login(admin)

    good = mock_response(json_data={"price": 360.0, "currency": "RUB"})
    with (
        override_settings(FLASK_SERVICE_URL="http://flask.test", FLASK_TIMEOUT_SECONDS=1),
        mock.patch("orders.services.requests.post", return_value=good) as post,
    ):
        resp = client.post(
            "/admin/orders/order/add/",
            {"address": "Lenina 1", "distance_km": "5.2", "delivery_type": dt.pk, "_save": "Save"},
        )

    assert resp.status_code == 302
    order = Order.objects.get(address="Lenina 1")
    assert order.status == Order.Status.CALCULATED
    assert order.price == Decimal("360.00")

    assert post.call_args[0][0] == "http://flask.test/calculate-price"
    assert post.call_args[1]["json"] == {"distance_km": 5.2, "delivery_type": "car"}
    msgs = [str(m) for m in get_messages(resp.wsgi_request)]
    assert any("360.00 RUB" in m for m in msgs)


def test_admin_order_creation_flask_down_saves_error_no_crash():
    admin = get_user_model().objects.create_superuser("admin2", password="pw")
    dt = DeliveryType.objects.create(code="car", name="Car courier")

    client = Client()
    client.force_login(admin)

    with (
        override_settings(FLASK_SERVICE_URL="http://127.0.0.1:1", FLASK_TIMEOUT_SECONDS=0.2),
    ):
        resp = client.post(
            "/admin/orders/order/add/",
            {"address": "NoFlask", "distance_km": "4.0", "delivery_type": dt.pk, "_save": "Save"},
        )

    assert resp.status_code == 302
    order = Order.objects.get(address="NoFlask")
    assert order.status == Order.Status.ERROR and order.price is None
    msgs = [str(m) for m in get_messages(resp.wsgi_request)]
    assert any("failed" in m.lower() for m in msgs)


def test_admin_unknown_delivery_code_saves_error():
    admin = get_user_model().objects.create_superuser("admin3", password="pw")
    dt = DeliveryType.objects.create(code="helicopter", name="Helicopter")

    client = Client()
    client.force_login(admin)

    bad = mock_response(status=400, json_data={"error": "unknown delivery type: 'helicopter'"})
    with (
        override_settings(FLASK_SERVICE_URL="http://flask.test", FLASK_TIMEOUT_SECONDS=1),
        mock.patch("orders.services.requests.post", return_value=bad),
    ):
        resp = client.post(
            "/admin/orders/order/add/",
            {"address": "Sky", "distance_km": "5.2", "delivery_type": dt.pk, "_save": "Save"},
        )

    assert resp.status_code == 302
    order = Order.objects.get(address="Sky")
    assert order.status == Order.Status.ERROR and order.price is None


def test_models_registered_in_admin():
    from django.contrib import admin

    assert admin.site.is_registered(Order)
    assert admin.site.is_registered(DeliveryType)
