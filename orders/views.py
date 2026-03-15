from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from urllib.parse import urlparse

from User.models import ArtisanProfile
from payments.models import PaymentTransaction
from payments.services import safe_initiate_stk_push
from products.models import Product

from .models import Cart, CartItem, Order, OrderItem
from .cart_sync import (
	clear_user_cart,
	get_session_cart,
	save_session_cart,
	sync_user_cart_to_session,
)
from .services import release_order_allocations

# Create your views here.


def _sync_cart_for_authenticated_user(request):
	if not request.user.is_authenticated:
		return
	sync_user_cart_to_session(request, request.user)


SESSION_BUDGET_KEY = "shopping_budget_limit"


def _get_budget_limit(request):
	raw_value = request.session.get(SESSION_BUDGET_KEY)
	if raw_value in (None, ""):
		return None


def _normalize_kenyan_phone_number(raw_phone: str) -> str | None:
	"""Normalize user input into Daraja format: 2547XXXXXXXX or 2541XXXXXXXX."""
	if not raw_phone:
		return None

	cleaned = "".join(ch for ch in raw_phone.strip() if ch.isdigit() or ch == "+")
	if cleaned.startswith("+"):
		cleaned = cleaned[1:]

	if cleaned.startswith("07") and len(cleaned) == 10:
		cleaned = "254" + cleaned[1:]
	elif cleaned.startswith("01") and len(cleaned) == 10:
		cleaned = "254" + cleaned[1:]
	elif cleaned.startswith("7") and len(cleaned) == 9:
		cleaned = "254" + cleaned
	elif cleaned.startswith("1") and len(cleaned) == 9:
		cleaned = "254" + cleaned
	elif cleaned.startswith("2547") and len(cleaned) == 12:
		pass
	elif cleaned.startswith("2541") and len(cleaned) == 12:
		pass
	else:
		return None

	if not (
		(cleaned.startswith("2547") or cleaned.startswith("2541"))
		and len(cleaned) == 12
		and cleaned.isdigit()
	):
		return None

	return cleaned
	try:
		return Decimal(str(raw_value))
	except Exception:  # noqa: BLE001
		return None


def _build_cart_items(request):
	cart = get_session_cart(request)
	if not cart:
		return [], Decimal("0")

	product_ids = []
	for product_id in cart.keys():
		try:
			product_ids.append(int(product_id))
		except (TypeError, ValueError):
			continue
	products = Product.objects.filter(id__in=product_ids, is_active=True).select_related("artisan")
	products_by_id = {product.id: product for product in products}

	items = []
	total = Decimal("0")
	for product_id_str, quantity in cart.items():
		try:
			product_id = int(product_id_str)
		except (TypeError, ValueError):
			continue
		product = products_by_id.get(product_id)
		if not product:
			continue
		try:
			clean_quantity = min(max(int(quantity), 1), product.stock_quantity)
		except (TypeError, ValueError):
			clean_quantity = 1
		subtotal = product.price * clean_quantity
		items.append(
			{
				"product": product,
				"quantity": clean_quantity,
				"subtotal": subtotal,
			}
		)
		total += subtotal

	return items, total


def _get_safe_next_url(request, fallback_url):
	next_url = (request.POST.get("next") or "").strip()
	if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
		return next_url
	return fallback_url


def _validate_daraja_callback_url(callback_url: str) -> tuple[bool, str]:
	"""Daraja requires a valid public callback URL (typically HTTPS, non-localhost)."""
	if not callback_url:
		return False, "DARAJA callback URL is missing."

	try:
		parsed = urlparse(callback_url)
	except Exception:  # noqa: BLE001
		return False, "DARAJA callback URL is malformed."

	if parsed.scheme not in {"https", "http"}:
		return False, "DARAJA callback URL must start with http:// or https://."

	hostname = (parsed.hostname or "").lower()
	if not hostname:
		return False, "DARAJA callback URL host is missing."

	if hostname in {"localhost", "127.0.0.1", "0.0.0.0"}:
		return False, "DARAJA callback URL must be publicly accessible, not localhost."

	if not parsed.path:
		return False, "DARAJA callback URL must include a callback path."

	return True, ""


def cart_view(request):
	_sync_cart_for_authenticated_user(request)
	items, total = _build_cart_items(request)
	budget_limit = _get_budget_limit(request)
	context = {
		"items": items,
		"cart_total": total,
		"budget_limit": budget_limit,
		"budget_reached": bool(budget_limit and total >= budget_limit),
	}
	return render(request, "orders/cart.html", context)


def add_to_cart(request, slug):
	if request.method != "POST":
		return redirect("products:detail", slug=slug)

	redirect_target = _get_safe_next_url(request, reverse("orders:cart"))

	product = get_object_or_404(Product, slug=slug, is_active=True)
	try:
		quantity = max(int(request.POST.get("quantity", 1)), 1)
	except (TypeError, ValueError):
		quantity = 1

	if request.user.is_authenticated and request.user == product.artisan:
		messages.error(request, "You cannot buy your own product.")
		return redirect(redirect_target)

	if quantity > product.stock_quantity:
		messages.error(request, "Selected quantity exceeds available stock.")
		return redirect(redirect_target)

	if request.user.is_authenticated:
		cart, _ = Cart.objects.get_or_create(user=request.user)
		cart_item, created = CartItem.objects.get_or_create(
			cart=cart,
			product=product,
			defaults={"quantity": min(quantity, product.stock_quantity)},
		)
		if not created:
			cart_item.quantity = min(cart_item.quantity + quantity, product.stock_quantity)
			cart_item.save(update_fields=["quantity"])
		sync_user_cart_to_session(request, request.user)
		messages.success(request, "Product added to your cart.")
		return redirect(redirect_target)

	cart = get_session_cart(request)
	product_id = str(product.id)
	existing_quantity = int(cart.get(product_id, 0))
	cart[product_id] = min(existing_quantity + quantity, product.stock_quantity)
	save_session_cart(request, cart)

	messages.success(request, "Product added to your cart.")
	return redirect(redirect_target)


def remove_cart_item(request, slug):
	is_ajax = request.headers.get("x-requested-with") == "XMLHttpRequest"

	if request.method != "POST":
		if is_ajax:
			return JsonResponse({"ok": False, "error": "Invalid method"}, status=405)
		return redirect("orders:cart")

	product = get_object_or_404(Product, slug=slug)
	if request.user.is_authenticated:
		cart = Cart.objects.filter(user=request.user).first()
		if cart:
			CartItem.objects.filter(cart=cart, product=product).delete()
		sync_user_cart_to_session(request, request.user)
		if is_ajax:
			_, cart_total = _build_cart_items(request)
			return JsonResponse(
				{
					"ok": True,
					"removed": True,
					"product_id": product.id,
					"cart_total": str(cart_total),
				}
			)
		messages.info(request, "Item removed from cart.")
		return redirect("orders:cart")

	cart = get_session_cart(request)
	product_id = str(product.id)
	if product_id in cart:
		del cart[product_id]
		save_session_cart(request, cart)
	if is_ajax:
		_, cart_total = _build_cart_items(request)
		return JsonResponse(
			{
				"ok": True,
				"removed": True,
				"product_id": product.id,
				"cart_total": str(cart_total),
			}
		)
	messages.info(request, "Item removed from cart.")
	return redirect("orders:cart")


def update_cart_item_quantity(request, slug):
	is_ajax = request.headers.get("x-requested-with") == "XMLHttpRequest"

	if request.method != "POST":
		if is_ajax:
			return JsonResponse({"ok": False, "error": "Invalid method"}, status=405)
		return redirect("orders:cart")

	product = get_object_or_404(Product, slug=slug, is_active=True)
	try:
		quantity = int(request.POST.get("quantity", 1))
	except (TypeError, ValueError):
		quantity = 1

	if quantity <= 0:
		if is_ajax:
			return remove_cart_item(request, slug)
		return remove_cart_item(request, slug)

	quantity = min(quantity, product.stock_quantity)

	if request.user.is_authenticated:
		cart = Cart.objects.filter(user=request.user).first()
		if not cart:
			if is_ajax:
				return JsonResponse({"ok": False, "error": "Your cart is empty."}, status=400)
			messages.error(request, "Your cart is empty.")
			return redirect("orders:cart")

		cart_item = CartItem.objects.filter(cart=cart, product=product).first()
		if not cart_item:
			if is_ajax:
				return JsonResponse({"ok": False, "error": "Item not found in your cart."}, status=404)
			messages.error(request, "Item not found in your cart.")
			return redirect("orders:cart")

		cart_item.quantity = quantity
		cart_item.save(update_fields=["quantity"])
		sync_user_cart_to_session(request, request.user)

		items, cart_total = _build_cart_items(request)
		item_data = next((item for item in items if item["product"].id == product.id), None)
		if is_ajax and item_data:
			return JsonResponse(
				{
					"ok": True,
					"product_id": product.id,
					"quantity": item_data["quantity"],
					"line_subtotal": str(item_data["subtotal"]),
					"cart_total": str(cart_total),
				}
			)

		messages.success(request, "Cart quantity updated.")
		return redirect("orders:cart")

	cart = get_session_cart(request)
	product_id = str(product.id)
	if product_id not in cart:
		if is_ajax:
			return JsonResponse({"ok": False, "error": "Item not found in your cart."}, status=404)
		messages.error(request, "Item not found in your cart.")
		return redirect("orders:cart")

	cart[product_id] = quantity
	save_session_cart(request, cart)

	items, cart_total = _build_cart_items(request)
	item_data = next((item for item in items if item["product"].id == product.id), None)
	if is_ajax and item_data:
		return JsonResponse(
			{
				"ok": True,
				"product_id": product.id,
				"quantity": item_data["quantity"],
				"line_subtotal": str(item_data["subtotal"]),
				"cart_total": str(cart_total),
			}
		)

	messages.success(request, "Cart quantity updated.")
	return redirect("orders:cart")


def set_budget_limit(request):
	if request.method != "POST":
		return redirect("orders:cart")

	try:
		budget_value = Decimal(request.POST.get("budget_limit", "0"))
	except Exception:  # noqa: BLE001
		messages.error(request, "Invalid budget amount.")
		return redirect("orders:cart")

	if budget_value <= 0:
		messages.error(request, "Budget must be greater than zero.")
		return redirect("orders:cart")

	request.session[SESSION_BUDGET_KEY] = str(budget_value)
	request.session.modified = True
	messages.success(request, "Shopping budget saved.")
	return redirect("orders:cart")


def clear_budget_limit(request):
	if request.method != "POST":
		return redirect("orders:cart")

	request.session.pop(SESSION_BUDGET_KEY, None)
	request.session.modified = True
	messages.info(request, "Shopping budget cleared.")
	return redirect("orders:cart")


@login_required
def checkout_view(request):
	_sync_cart_for_authenticated_user(request)
	cart_items, cart_total = _build_cart_items(request)

	if not cart_items:
		messages.error(request, "Your cart is empty.")
		return redirect("orders:cart")

	if request.method == "POST":
		phone_input = request.POST.get("phone_number", "").strip()
		normalized_phone_number = _normalize_kenyan_phone_number(phone_input)
		if not normalized_phone_number:
			messages.error(
				request,
				"Enter a valid Kenyan phone number (e.g. 07XXXXXXXX, 01XXXXXXXX, 7XXXXXXXX, 1XXXXXXXX, or 2547/2541 format).",
			)
			return redirect("orders:checkout")

		callback_url = settings.DARAJA_CALLBACK_URL or request.build_absolute_uri(
			reverse("payments:daraja_callback")
		)
		is_callback_valid, callback_error = _validate_daraja_callback_url(callback_url)
		if not is_callback_valid:
			messages.error(
				request,
				f"{callback_error} Set DARAJA_CALLBACK_URL in .env to a public URL, e.g. https://<your-domain>/payments/daraja/callback/.",
			)
			return redirect("orders:checkout")

		with transaction.atomic():
			total = Decimal("0")

			for item in cart_items:
				product = item["product"]
				quantity = item["quantity"]
				if quantity > product.stock_quantity:
					messages.error(
						request,
						f"Insufficient stock for {product.name}.",
					)
					return redirect("orders:cart")

				artisan_profile = ArtisanProfile.objects.select_for_update().filter(user=product.artisan).first()
				if artisan_profile:
					projected = artisan_profile.current_week_committed + quantity
					if projected > artisan_profile.weekly_capacity:
						messages.error(
							request,
							f"{product.artisan.username} is over weekly capacity for {product.name}.",
						)
						return redirect("orders:cart")

			order = Order.objects.create(customer=request.user, status=Order.Status.PENDING_PAYMENT)

			for item in cart_items:
				product = item["product"]
				quantity = item["quantity"]
				OrderItem.objects.create(
					order=order,
					product=product,
					artisan=product.artisan,
					quantity=quantity,
					price_at_purchase=product.price,
				)

				Product.objects.filter(pk=product.pk).update(stock_quantity=F("stock_quantity") - quantity)
				ArtisanProfile.objects.filter(user=product.artisan).update(
					current_week_committed=F("current_week_committed") + quantity
				)
				total += product.price * quantity

			order.total_amount = total
			order.save(update_fields=["total_amount", "updated_at"])

			payment = PaymentTransaction.objects.create(
				order=order,
				status=PaymentTransaction.Status.INITIATED,
				amount=total,
				phone_number=normalized_phone_number,
				raw_request_payload={"phone_number": normalized_phone_number},
			)

			ok, response_payload = safe_initiate_stk_push(order, normalized_phone_number, callback_url)

			payment.raw_response_payload = response_payload
			if ok and response_payload.get("ResponseCode") == "0":
				payment.status = PaymentTransaction.Status.PENDING
				payment.response_description = response_payload.get("ResponseDescription", "")
				payment.merchant_request_id = response_payload.get("MerchantRequestID", "")
				payment.checkout_request_id = response_payload.get("CheckoutRequestID", "")
				payment.save()

				save_session_cart(request, {})
				clear_user_cart(request.user)
				messages.success(request, "Order placed. Complete payment on your phone.")
			else:
				payment.status = PaymentTransaction.Status.FAILED
				payment.response_description = response_payload.get("details") or response_payload.get(
					"errorMessage", "STK initiation failed"
				)
				payment.save()

				order.status = Order.Status.CANCELLED
				order.save(update_fields=["status", "updated_at"])
				release_order_allocations(order)
				messages.error(request, "Payment request failed. Please try again.")

			return redirect("orders:detail", order_id=order.id)

	return render(request, "orders/checkout.html", {"items": cart_items, "cart_total": cart_total})


@login_required
def order_history(request):
	orders = Order.objects.filter(customer=request.user).prefetch_related("items", "payments")
	return render(request, "orders/order_history.html", {"orders": orders})


@login_required
def artisan_order_queue(request):
	if not ArtisanProfile.objects.filter(user=request.user).exists():
		messages.error(request, "Only artisans can access this page.")
		return redirect("user:profile")

	orders = Order.objects.filter(items__artisan=request.user).distinct().prefetch_related("items")
	status_filter = request.GET.get("status", "").strip()
	valid_statuses = {choice[0] for choice in Order.Status.choices}
	if status_filter in valid_statuses:
		orders = orders.filter(status=status_filter)

	context = {
		"orders": orders.order_by("-created_at"),
		"status_choices": Order.Status.choices,
	}
	return render(request, "orders/artisan_orders.html", context)


@login_required
def update_order_status(request, order_id):
	if request.method != "POST":
		return redirect("orders:detail", order_id=order_id)

	order = get_object_or_404(Order, id=order_id)
	if not order.items.filter(artisan=request.user).exists():
		raise Http404("Order not found")

	new_status = request.POST.get("status", "").strip()
	allowed_statuses = {
		Order.Status.PROCESSING,
		Order.Status.SHIPPED,
		Order.Status.COMPLETED,
		Order.Status.CANCELLED,
	}

	if new_status not in allowed_statuses:
		messages.error(request, "Selected status change is not allowed.")
		return redirect("orders:detail", order_id=order.id)

	if order.status in {Order.Status.CANCELLED, Order.Status.COMPLETED}:
		messages.error(request, "This order is closed and cannot be updated.")
		return redirect("orders:detail", order_id=order.id)

	if order.status == Order.Status.PENDING_PAYMENT and new_status != Order.Status.CANCELLED:
		messages.error(request, "Only paid orders can move to fulfillment statuses.")
		return redirect("orders:detail", order_id=order.id)

	order.status = new_status
	order.save(update_fields=["status", "updated_at"])
	messages.success(request, "Order status updated.")
	return redirect("orders:detail", order_id=order.id)


@login_required
def order_detail(request, order_id):
	order = get_object_or_404(Order.objects.prefetch_related("items__product", "payments"), id=order_id)
	artisan_can_manage = order.items.filter(artisan=request.user).exists()
	if order.customer != request.user and not artisan_can_manage:
		raise Http404("Order not found")

	context = {
		"order": order,
		"artisan_can_manage": artisan_can_manage,
		"allowed_statuses": [
			Order.Status.PROCESSING,
			Order.Status.SHIPPED,
			Order.Status.COMPLETED,
			Order.Status.CANCELLED,
		],
	}
	return render(request, "orders/order_detail.html", context)
