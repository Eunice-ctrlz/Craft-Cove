from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.shortcuts import redirect, render
from django.utils import timezone

from .forms import (
	ArtisanProfileForm,
	CustomerProfileForm,
	MarketplaceAuthenticationForm,
	MarketplaceUserCreationForm,
)
from .models import ArtisanProfile, CustomerProfile, UserSettings
from orders.models import Order, OrderItem
from orders.cart_sync import merge_session_cart_into_user_cart, sync_user_cart_to_session
from payments.models import PaymentTransaction
from products.wishlist_sync import merge_session_wishlist_into_user, sync_user_wishlist_to_session

# Create your views here.

def home_view(request):
	return render(request, "user/home.html")


def register_view(request):
	if request.user.is_authenticated:
		return redirect("user:profile")

	if request.method == "POST":
		form = MarketplaceUserCreationForm(request.POST)
		if form.is_valid():
			user = form.save(commit=False)
			user.email = form.cleaned_data["email"]
			user.save()

			selected_role = form.cleaned_data["role"]
			if selected_role == ArtisanProfile.Roles.ARTISAN:
				ArtisanProfile.objects.create(user=user)
			else:
				CustomerProfile.objects.create(user=user, email=user.email)

			UserSettings.objects.create(user=user)
			login(request, user)
			messages.success(request, "Welcome to Craft Cove. Your account has been created.")
			return redirect("user:profile")
	else:
		form = MarketplaceUserCreationForm()

	return render(request, "user/register.html", {"form": form})


def login_view(request):
	if request.user.is_authenticated:
		return redirect("user:profile")

	if request.method == "POST":
		form = MarketplaceAuthenticationForm(data=request.POST)
		if form.is_valid():
			user = form.get_user()
			login(request, user)
			merge_session_cart_into_user_cart(request, user)
			sync_user_cart_to_session(request, user)
			merge_session_wishlist_into_user(request, user)
			sync_user_wishlist_to_session(request, user)
			messages.success(request, "You are now logged in.")
			return redirect("user:profile")
	else:
		form = MarketplaceAuthenticationForm()

	return render(request, "user/login.html", {"form": form})


@login_required
def logout_view(request):
	if request.method == "POST":
		logout(request)
		messages.info(request, "You have been logged out.")
	return redirect("user:home")


@login_required
def profile_view(request):
	artisan_profile = ArtisanProfile.objects.filter(user=request.user).first()
	customer_profile = CustomerProfile.objects.filter(user=request.user).first()

	if artisan_profile:
		role = ArtisanProfile.Roles.ARTISAN
		profile_form_class = ArtisanProfileForm
		profile_instance = artisan_profile
	else:
		role = CustomerProfile.Roles.CUSTOMER
		profile_form_class = CustomerProfileForm
		profile_instance = customer_profile

	if request.method == "POST":
		profile_form = profile_form_class(request.POST, instance=profile_instance)
		if profile_form.is_valid():
			profile_form.save()
			messages.success(request, "Profile updated successfully.")
			return redirect("user:profile")
	else:
		profile_form = profile_form_class(instance=profile_instance)

	context = {
		"profile_form": profile_form,
		"role": role,
	}
	return render(request, "user/profile.html", context)


@login_required
def dashboard_view(request):
	now = timezone.now()
	week_start = now - timezone.timedelta(days=7)

	is_artisan = ArtisanProfile.objects.filter(user=request.user).exists()
	is_admin = request.user.is_staff or request.user.is_superuser

	if is_artisan:
		artisan_items = OrderItem.objects.filter(artisan=request.user).select_related("order")
		orders_this_week = artisan_items.filter(order__created_at__gte=week_start).values("order_id").distinct().count()
		paid_orders = artisan_items.filter(order__status=Order.Status.PAID).values("order_id").distinct().count()
		units_this_week = artisan_items.filter(order__created_at__gte=week_start).aggregate(total=Sum("quantity"))["total"] or 0
		artisan_profile = ArtisanProfile.objects.get(user=request.user)
		utilization = 0
		if artisan_profile.weekly_capacity > 0:
			utilization = round((units_this_week / artisan_profile.weekly_capacity) * 100, 2)

		context = {
			"dashboard_type": "artisan",
			"orders_this_week": orders_this_week,
			"paid_orders": paid_orders,
			"units_this_week": units_this_week,
			"weekly_capacity": artisan_profile.weekly_capacity,
			"utilization": utilization,
			"recent_items": artisan_items.order_by("-order__created_at")[:10],
		}
		return render(request, "user/dashboard.html", context)

	if is_admin:
		orders_this_week = Order.objects.filter(created_at__gte=week_start).count()
		pending_payments = PaymentTransaction.objects.filter(status=PaymentTransaction.Status.PENDING).count()
		failed_payments = PaymentTransaction.objects.filter(status=PaymentTransaction.Status.FAILED).count()
		top_artisans = (
			OrderItem.objects.filter(order__created_at__gte=week_start)
			.values("artisan__username")
			.annotate(total_units=Sum("quantity"), total_orders=Count("order", distinct=True))
			.order_by("-total_units")[:10]
		)

		context = {
			"dashboard_type": "admin",
			"orders_this_week": orders_this_week,
			"pending_payments": pending_payments,
			"failed_payments": failed_payments,
			"top_artisans": top_artisans,
		}
		return render(request, "user/dashboard.html", context)

	messages.info(request, "Dashboard is available for artisans and admin users.")
	return redirect("user:profile")
