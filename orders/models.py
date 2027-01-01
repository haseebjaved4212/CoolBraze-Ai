"""Database models for products, customer orders, and refund requests."""

from django.db import models
from django.contrib.auth.models import User


class Product(models.Model):
    """Catalog item available for purchase by customers."""

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.CharField(max_length=100)
    in_stock = models.BooleanField(default=True)

    def __str__(self):
        """Return the product's display name."""
        return self.name



class Order(models.Model):
    """Represents a single product order placed by a user."""

    # Allowed lifecycle states for an order.
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("dispatched", "Dispatched"),
        ("delivered", "Delivered"),
        ("cancelled", "Cancelled"),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="orders")
    # Preserve order history if the referenced catalog product is deleted.
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, related_name="orders")
    # Snapshot of the product name at the time the order was placed.
    product_name = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    carrier = models.CharField(max_length=100, blank=True)
    tracking_number = models.CharField(max_length=100, blank=True)
    # Delivery address or fulfillment notes.
    delivery = models.TextField(blank=True)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField(auto_now=True, null=True)

    def __str__(self):
        """Return a readable summary containing the order ID, product, and status."""
        return f"Order #{self.id} - {self.product_name} ({self.status})"



class RefundRequest(models.Model):
    """Tracks a customer's refund request associated with an order."""

    # Allowed review states for a refund request.
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("denied", "Denied"),
    ]
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="refund_requests")
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="refund_requests")
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending') # get_status_display()
    created_at = models.DateTimeField()

    def __str__(self):
        """Return a readable summary referencing the related order and status."""
        return f"Refund for Order #{self.order.id} - {self.status}"
