from django.contrib import admin

from .models import PaymentTransaction

# Register your models here.


@admin.register(PaymentTransaction)
class PaymentTransactionAdmin(admin.ModelAdmin):
	list_display = (
		"id",
		"order",
		"provider",
		"status",
		"amount",
		"phone_number",
		"created_at",
	)
	list_filter = ("provider", "status", "created_at")
	search_fields = ("order__id", "phone_number", "checkout_request_id", "mpesa_receipt_number")
