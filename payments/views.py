import json

from django.http import HttpResponseBadRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from orders.models import Order
from orders.services import release_order_allocations

from .models import PaymentTransaction

# Create your views here.


def _extract_callback_values(callback_metadata: list[dict]) -> dict:
	values = {}
	for item in callback_metadata:
		name = item.get("Name")
		if not name:
			continue
		values[name] = item.get("Value")
	return values


@csrf_exempt
def daraja_callback(request):
	if request.method != "POST":
		return HttpResponseBadRequest("Invalid method")

	try:
		payload = json.loads(request.body.decode("utf-8"))
	except json.JSONDecodeError:
		return HttpResponseBadRequest("Invalid JSON")

	body = payload.get("Body", {}).get("stkCallback", {})
	checkout_request_id = body.get("CheckoutRequestID", "")
	result_code = body.get("ResultCode")
	result_desc = body.get("ResultDesc", "")
	callback_items = body.get("CallbackMetadata", {}).get("Item", [])
	callback_values = _extract_callback_values(callback_items)

	if not checkout_request_id:
		return HttpResponseBadRequest("Missing checkout request id")

	payment = PaymentTransaction.objects.filter(checkout_request_id=checkout_request_id).select_related("order").first()
	if not payment:
		return HttpResponseBadRequest("Unknown transaction")

	if payment.callback_processed:
		return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})

	payment.raw_callback_payload = payload
	payment.response_description = result_desc
	payment.provider_reference = str(callback_values.get("MpesaReceiptNumber", ""))
	payment.mpesa_receipt_number = str(callback_values.get("MpesaReceiptNumber", ""))

	order = payment.order
	if result_code == 0:
		payment.status = PaymentTransaction.Status.SUCCESS
		order.status = Order.Status.PAID
	else:
		payment.status = PaymentTransaction.Status.FAILED
		order.status = Order.Status.CANCELLED

	payment.callback_processed = True
	payment.save(update_fields=[
		"raw_callback_payload",
		"response_description",
		"provider_reference",
		"mpesa_receipt_number",
		"status",
		"callback_processed",
		"updated_at",
	])
	order.save(update_fields=["status", "updated_at"])
	if order.status == Order.Status.CANCELLED:
		release_order_allocations(order)

	return JsonResponse({"ResultCode": 0, "ResultDesc": "Accepted"})
