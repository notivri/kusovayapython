import json

import pytest

from flask_service.app import create_app


@pytest.fixture
def client():
    app = create_app()
    app.testing = False
    with app.test_client() as c:
        yield c


def post(client, body, raw=None):
    if raw is not None:
        return client.post("/calculate-price", data=raw, content_type="application/json")
    return client.post("/calculate-price", data=json.dumps(body), content_type="application/json")


def test_success_car(client):
    r = post(client, {"distance_km": 5.2, "delivery_type": "car"})
    assert r.status_code == 200
    assert r.get_json() == {"price": 360.0, "currency": "RUB"}
    assert r.headers["Content-Type"].startswith("application/json")


def test_success_all_types_same_distance(client):
    expected = {"foot": 200.0, "car": 360.0, "express": 540.0}
    for delivery_type, price in expected.items():
        r = post(client, {"distance_km": 5.2, "delivery_type": delivery_type})
        assert r.status_code == 200
        assert r.get_json()["price"] == price
        assert r.get_json()["currency"] == "RUB"


def test_integer_distance_accepted(client):
    r = post(client, {"distance_km": 3, "delivery_type": "car"})
    assert r.status_code == 200 and r.get_json()["price"] == 250.0


def test_zero_distance(client):
    assert post(client, {"distance_km": 0, "delivery_type": "car"}).get_json()["price"] == 100.0
    assert post(client, {"distance_km": 0, "delivery_type": "express"}).get_json()["price"] == 150.0
    assert post(client, {"distance_km": 0, "delivery_type": "foot"}).get_json()["price"] == 200.0


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"distance_km": 5.2},
        {"delivery_type": "car"},
        {"distance_km": 5.2, "delivery_type": ""},
        {"distance_km": 5.2, "delivery_type": "  "},
        {"distance_km": 5.2, "delivery_type": 5},
        {"distance_km": 5.2, "delivery_type": None},
        {"distance_km": 5.2, "delivery_type": True},
        {"distance_km": -1, "delivery_type": "car"},
        {"distance_km": -0.001, "delivery_type": "car"},
        {"distance_km": "5.2", "delivery_type": "car"},
        {"distance_km": True, "delivery_type": "car"},
        {"distance_km": None, "delivery_type": "car"},
        {"distance_km": [5.2], "delivery_type": "car"},
        {"distance_km": {"km": 5.2}, "delivery_type": "car"},
    ],
)
def test_invalid_payloads_return_400(client, body):
    r = post(client, body)
    assert r.status_code == 400
    assert isinstance(r.get_json().get("error"), str) and r.get_json()["error"]


def test_unknown_delivery_type_returns_400(client):
    r = post(client, {"distance_km": 5.2, "delivery_type": "helicopter"})
    assert r.status_code == 400 and "unknown delivery type" in r.get_json()["error"]


def test_invalid_json_body_returns_400(client):
    r = post(client, None, raw="{not json")
    assert r.status_code == 400 and "error" in r.get_json()


def test_empty_body_returns_400(client):
    r = client.post("/calculate-price", content_type="application/json")
    assert r.status_code == 400 and "error" in r.get_json()


def test_body_must_be_object_not_array_or_scalar(client):
    for raw in ("[1, 2]", '"hello"', "5", "true", "null"):
        r = post(client, None, raw=raw)
        assert r.status_code == 400, raw


def test_nan_and_infinity_distance_rejected(client):

    for raw in (
        '{"distance_km": NaN, "delivery_type": "car"}',
        '{"distance_km": Infinity, "delivery_type": "car"}',
        '{"distance_km": -Infinity, "delivery_type": "car"}',
        '{"distance_km": 1' + "0" * 400 + ', "delivery_type": "car"}',
    ):
        r = post(client, None, raw=raw)
        assert r.status_code == 400, raw


def test_uncomputable_price_returns_400(client):
    r = post(client, {"distance_km": 1e30, "delivery_type": "car"})
    assert r.status_code == 400 and "error" in r.get_json()


def test_wrong_method_returns_405(client):
    assert client.get("/calculate-price").status_code == 405


def test_error_body_is_json(client):
    r = post(client, {"distance_km": -1, "delivery_type": "car"})
    assert r.headers["Content-Type"].startswith("application/json")
    assert set(r.get_json()) == {"error"}


def test_interactive_demo_page(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.headers["Content-Type"].startswith("text/html")
    body = r.get_data(as_text=True)
    assert (
        "action" in body or "fetch('/calculate-price'" in body or 'fetch("/calculate-price"' in body
    )
    assert "/calculate-price" in body
    for code in ("foot", "car", "express"):
        assert code in body


def test_internal_error_returns_json_500(client, monkeypatch):
    def boom(_code):
        raise RuntimeError("boom")

    monkeypatch.setattr("flask_service.app.create_delivery", boom)
    r = post(client, {"distance_km": 5.2, "delivery_type": "car"})
    assert r.status_code == 500
    assert r.get_json() == {"error": "internal server error"}
