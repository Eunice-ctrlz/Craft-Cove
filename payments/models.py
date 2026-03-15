from django.db import models

from orders.models import Order

# Create your models here.


class PaymentTransaction(models.Model):
	class Provider(models.TextChoices):
		DARAJA = "daraja", "Daraja"

	class Status(models.TextChoices):
		INITIATED = "initiated", "Initiated"
		PENDING = "pending", "Pending"
		SUCCESS = "success", "Success"
		FAILED = "failed", "Failed"

	order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments")
	provider = models.CharField(max_length=20, choices=Provider.choices, default=Provider.DARAJA)
	status = models.CharField(max_length=20, choices=Status.choices, default=Status.INITIATED)
	amount = models.DecimalField(max_digits=12, decimal_places=2)
	phone_number = models.CharField(max_length=20)
	merchant_request_id = models.CharField(max_length=120, blank=True)
	checkout_request_id = models.CharField(max_length=120, blank=True)
	mpesa_receipt_number = models.CharField(max_length=120, blank=True)
	response_description = models.TextField(blank=True)
	provider_reference = models.CharField(max_length=120, blank=True)
	callback_processed = models.BooleanField(default=False)
	raw_request_payload = models.JSONField(default=dict, blank=True)
	raw_response_payload = models.JSONField(default=dict, blank=True)
	raw_callback_payload = models.JSONField(default=dict, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ("-created_at",)

	def __str__(self):
		return f"Payment {self.id} for order {self.order_id}"
