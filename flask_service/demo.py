from flask import render_template

from .delivery import DELIVERY_TYPES

EXAMPLE_REQUEST = '{\n  "distance_km": 5.2,\n  "delivery_type": "car"\n}'


def render_demo_page() -> str:
    return render_template(
        "demo.html",
        types=DELIVERY_TYPES.values(),
        example_request=EXAMPLE_REQUEST,
    )
