from django.contrib import admin, messages
from django.db.models import Count
from django.utils.html import format_html

from .models import DeliveryType, Order
from .services import apply_pricing

STATUS_COLORS = {
    Order.Status.NEW: "#6c757d",
    Order.Status.CALCULATED: "#198754",
    Order.Status.ERROR: "#dc3545",
}


@admin.register(DeliveryType)
class DeliveryTypeAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "orders_count")
    search_fields = ("code", "name")
    ordering = ("name",)
    empty_value_display = "-"

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(orders_total=Count("orders"))

    @admin.display(description="orders", ordering="orders_total")
    def orders_count(self, obj):
        return obj.orders_total


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "address",
        "distance_km",
        "delivery_type",
        "status_badge",
        "price",
        "currency",
        "created_at",
    )
    list_filter = ("status", "delivery_type")
    search_fields = ("address",)
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
    list_per_page = 25
    empty_value_display = "-"
    save_on_top = True

    readonly_fields = ("status", "price", "currency", "created_at")

    fieldsets = (
        ("Order", {"fields": ("address", "distance_km", "delivery_type")}),
        ("Pricing (set automatically from Flask)", {"fields": ("status", "price", "currency")}),
        ("Meta", {"fields": ("created_at",)}),
    )

    @admin.display(description="status", ordering="status")
    def status_badge(self, obj):
        color = STATUS_COLORS.get(obj.status, "#6c757d")
        return format_html(
            '<span style="color:{};font-weight:600;">● {}</span>', color, obj.get_status_display()
        )

    def save_model(self, request, obj, form, change):
        result = apply_pricing(obj)
        if result.ok:
            messages.success(
                request,
                f"Price calculated by Flask: {obj.price} {result.currency}.",
            )
        else:
            messages.error(
                request,
                f"Price calculation failed: {result.error}. "
                f"Order saved with status '{Order.Status.ERROR}'.",
            )
        super().save_model(request, obj, form, change)
