from abc import ABC, abstractmethod
from decimal import ROUND_HALF_UP, Decimal

CURRENCY = "RUB"
MONEY_QUANTUM = Decimal("0.01")


def _money(value: Decimal) -> Decimal:
    return value.quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


class Delivery(ABC):
    code: str
    name: str

    @abstractmethod
    def calculate_price(self, distance_km: float) -> Decimal:
        raise NotImplementedError


class FootCourier(Delivery):
    code = "foot"
    name = "Foot courier"
    fixed_price = Decimal(200)

    def calculate_price(self, distance_km: float) -> Decimal:
        return _money(self.fixed_price)


class CarCourier(Delivery):
    code = "car"
    name = "Car courier"
    base_rate = Decimal(100)
    per_km_rate = Decimal(50)

    def calculate_price(self, distance_km: float) -> Decimal:
        distance = Decimal(str(distance_km))
        return _money(self.base_rate + self.per_km_rate * distance)


class ExpressCourier(CarCourier):
    code = "express"
    name = "Express courier"
    multiplier = Decimal("1.5")

    def calculate_price(self, distance_km: float) -> Decimal:
        return _money(super().calculate_price(distance_km) * self.multiplier)


DELIVERY_TYPES: dict[str, type[Delivery]] = {
    cls.code: cls for cls in (FootCourier, CarCourier, ExpressCourier)
}


class UnknownDeliveryType(ValueError):
    pass


def create_delivery(delivery_type: str) -> Delivery:
    try:
        cls = DELIVERY_TYPES[delivery_type]
    except KeyError:
        raise UnknownDeliveryType(delivery_type) from None
    return cls()
