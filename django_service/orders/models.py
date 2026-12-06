from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class DeliveryType(models.Model):
    code = models.CharField(
        max_length=32,
        unique=True,
        help_text="Machine code sent to Flask as `delivery_type`; "
        "must match a Flask tariff (e.g. foot / car / express).",
    )
    name = models.CharField(
        max_length=100,
        help_text="Human-readable name.",
    )

    class Meta:
        ordering = ["name"]
        verbose_name = "delivery type"
        verbose_name_plural = "delivery types"

    def __str__(self):
        return f"{self.name} ({self.code})"


class Order(models.Model):
    class Status(models.TextChoices):
        NEW = "new", "New"
        CALCULATED = "calculated", "Calculated"
        ERROR = "error", "Error"

    address = models.CharField(max_length=255, help_text="Delivery address.")
    distance_km = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(Decimal(0))],
        help_text="Distance in kilometres, >= 0. Sent to Flask.",
    )
    delivery_type = models.ForeignKey(
        DeliveryType,
        on_delete=models.PROTECT,
        related_name="orders",
        help_text="Courier type; its `code` selects the Flask tariff.",
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.NEW,
        help_text="Set automatically: new -> calculated | error.",
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Total cost; filled automatically after Flask responds.",
    )
    currency = models.CharField(
        max_length=8,
        null=True,
        blank=True,
        help_text="Currency returned by Flask; filled automatically after Flask responds.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "order"
        verbose_name_plural = "orders"

    def __str__(self):
        return f"Order #{self.pk}: {self.address} ({self.delivery_type.code})"
