from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class DeliveryType(models.Model):
    code = models.CharField(
        max_length=32,
        unique=True,
    )
    name = models.CharField(
        max_length=100,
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
    )
    delivery_type = models.ForeignKey(
        DeliveryType,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.NEW,
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
    )
    currency = models.CharField(
        max_length=8,
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "order"
        verbose_name_plural = "orders"

    def __str__(self):
        return f"Order #{self.pk}: {self.address} ({self.delivery_type.code})"
