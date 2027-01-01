"""Django admin configuration for the orders app.

Registers the ``Product``, ``Order``, and ``RefundRequest`` models with custom
list displays to make catalog items, shipments, and refunds easier to inspect.
"""

from django.contrib import admin
from .models import Product, Order, RefundRequest


class ProductAdmin(admin.ModelAdmin):
    """Admin list configuration for ``Product`` records."""

    list_display = ['name', 'price', 'category', 'in_stock']


class OrderAdmin(admin.ModelAdmin):
    """Admin list configuration for ``Order`` records."""

    list_display = ['user', 'product_name', 'amount', 'status', 'carrier', 'tracking_number']


class RefundRequestAdmin(admin.ModelAdmin):
    """Admin list configuration for ``RefundRequest`` records."""

    list_display = ['order', 'user', 'reason', 'status', 'created_at']


# Register models with their corresponding admin configurations.
admin.site.register(Product, ProductAdmin)
admin.site.register(Order, OrderAdmin)
admin.site.register(RefundRequest, RefundRequestAdmin)


