from decimal import Decimal

from django.contrib.auth.models import User
from django.db import models

from products.models import Product

# Create your models here.


class Cart(models.Model):
	user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="cart")
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	def __str__(self):
		return f"Cart for {self.user.username}"

	@property
	def total_amount(self) -> Decimal:
		return sum((item.subtotal for item in self.items.select_related("product")), Decimal("0"))


class CartItem(models.Model):
	cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
	product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="cart_items")
	quantity = models.PositiveIntegerField(default=1)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		unique_together = ("cart", "product")

	def __str__(self):
		return f"{self.product.name} x{self.quantity}"

	@property
	def subtotal(self) -> Decimal:
		return self.product.price * self.quantity


class Order(models.Model):
	class Status(models.TextChoices):
		PENDING_PAYMENT = "pending_payment", "Pending Payment"
		PAID = "paid", "Paid"
		PROCESSING = "processing", "Processing"
		SHIPPED = "shipped", "Shipped"
		COMPLETED = "completed", "Completed"
		CANCELLED = "cancelled", "Cancelled"

	customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="orders")
	status = models.CharField(max_length=30, choices=Status.choices, default=Status.PENDING_PAYMENT)
	total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	def __str__(self):
		return f"Order {self.id} by {self.customer.username}"


class OrderItem(models.Model):
	order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
	product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="order_items")
	artisan = models.ForeignKey(User, on_delete=models.PROTECT, related_name="artisan_order_items")
	quantity = models.PositiveIntegerField()
	price_at_purchase = models.DecimalField(max_digits=10, decimal_places=2)
	created_at = models.DateTimeField(auto_now_add=True)

	def __str__(self):
		return f"Order {self.order.id} - {self.product.name}"

	@property
	def subtotal(self) -> Decimal:
		return self.price_at_purchase * self.quantity
