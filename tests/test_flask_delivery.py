from abc import ABC
from decimal import Decimal

import pytest

from flask_service.delivery import (
    CURRENCY,
    DELIVERY_TYPES,
    CarCourier,
    Delivery,
    ExpressCourier,
    FootCourier,
    UnknownDeliveryType,
    create_delivery,
)

KM = 5.2


def test_base_class_is_abstract():
    assert issubclass(Delivery, ABC)
    with pytest.raises(TypeError):
        Delivery()


def test_base_class_defines_common_interface():
    assert hasattr(Delivery, "calculate_price")
    assert getattr(Delivery.calculate_price, "__isabstractmethod__", False)


def test_currency_constant():
    assert CURRENCY == "RUB"


def test_foot_courier_fixed_price_regardless_of_distance():
    foot = FootCourier()
    assert foot.calculate_price(0) == Decimal("200.00")
    assert foot.calculate_price(KM) == Decimal("200.00")
    assert foot.calculate_price(9999.9) == Decimal("200.00")


def test_car_courier_base_rate_at_zero_distance():
    assert CarCourier().calculate_price(0) == Decimal("100.00")


def test_car_courier_base_plus_per_km():
    car = CarCourier()
    assert car.calculate_price(KM) == Decimal("360.00")
    assert car.calculate_price(3) == Decimal("250.00")
    assert car.calculate_price(0.1) == Decimal("105.00")


def test_car_courier_rounding_two_places():

    assert CarCourier().calculate_price(0.001) == Decimal("100.05")


def test_express_inherits_car_courier():
    assert issubclass(ExpressCourier, CarCourier)
    assert issubclass(ExpressCourier, Delivery)


def test_express_is_car_times_multiplier():
    express = ExpressCourier()
    assert express.calculate_price(KM) == Decimal("540.00")
    assert express.calculate_price(0) == Decimal("150.00")

    car = CarCourier()
    for km in (0, 1, 2.5, 5.2, 10):
        assert express.calculate_price(km) == (car.calculate_price(km) * Decimal("1.5")).quantize(
            Decimal("0.01")
        )


def test_same_distance_different_types_different_price():
    prices = {
        cls.code: cls().calculate_price(KM) for cls in (FootCourier, CarCourier, ExpressCourier)
    }
    assert prices == {
        "foot": Decimal("200.00"),
        "car": Decimal("360.00"),
        "express": Decimal("540.00"),
    }


def test_polymorphic_call_through_base_type():
    deliveries: list[Delivery] = [FootCourier(), CarCourier(), ExpressCourier()]
    results = [d.calculate_price(KM) for d in deliveries]
    assert len(set(results)) == 3


def test_registry_maps_codes_to_classes():
    assert DELIVERY_TYPES == {"foot": FootCourier, "car": CarCourier, "express": ExpressCourier}
    assert create_delivery("foot").__class__ is FootCourier
    assert create_delivery("car").__class__ is CarCourier
    assert create_delivery("express").__class__ is ExpressCourier


def test_unknown_delivery_type_raises():
    with pytest.raises(UnknownDeliveryType):
        create_delivery("helicopter")
    with pytest.raises(UnknownDeliveryType):
        create_delivery("")


def test_open_closed_new_tariff_without_touching_callers():
    class EcoCourier(Delivery):
        code = "eco"
        name = "Eco courier"

        def calculate_price(self, distance_km):
            return Decimal("150.00")

    eco: Delivery = EcoCourier()
    assert eco.calculate_price(KM) == Decimal("150.00")
