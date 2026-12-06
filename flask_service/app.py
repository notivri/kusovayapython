import math
from decimal import InvalidOperation

from flask import Flask, jsonify, request

from .delivery import CURRENCY, UnknownDeliveryType, create_delivery
from .demo import render_demo_page

DISTANCE_FIELD = "distance_km"
DELIVERY_TYPE_FIELD = "delivery_type"


def _validate_payload(payload: object) -> str | None:
    if not isinstance(payload, dict):
        return "request body must be a JSON object"
    delivery_type = payload.get(DELIVERY_TYPE_FIELD)
    if not isinstance(delivery_type, str) or not delivery_type:
        return f"field '{DELIVERY_TYPE_FIELD}' must be a non-empty string"
    distance = payload.get(DISTANCE_FIELD)
    if isinstance(distance, bool) or not isinstance(distance, (int, float)):
        return f"field '{DISTANCE_FIELD}' must be a number"
    try:
        finite = math.isfinite(distance)
    except OverflowError:
        finite = False
    if not finite or distance < 0:
        return f"field '{DISTANCE_FIELD}' must be a finite number >= 0"
    return None


def create_app() -> Flask:
    app = Flask(__name__)

    @app.get("/")
    def demo():
        return render_demo_page()

    @app.post("/calculate-price")
    def calculate_price():
        payload = request.get_json(silent=True)
        error = _validate_payload(payload)
        if error is not None:
            return jsonify(error=error), 400

        delivery_type = payload[DELIVERY_TYPE_FIELD]
        distance_km = payload[DISTANCE_FIELD]
        try:
            delivery = create_delivery(delivery_type)
        except UnknownDeliveryType:
            return jsonify(error=f"unknown delivery type: {delivery_type!r}"), 400

        try:
            price = delivery.calculate_price(distance_km)
        except (InvalidOperation, ValueError):
            return jsonify(error="cannot calculate price for the given data"), 400

        return jsonify(price=float(price), currency=CURRENCY), 200

    @app.errorhandler(500)
    def internal_error(_e):
        return jsonify(error="internal server error"), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(port=5000)
