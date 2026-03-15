from difflib import SequenceMatcher

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.models import User
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from User.models import ArtisanProfile
from products.wishlist_sync import (
	get_session_wishlist_ids,
	merge_session_wishlist_into_user,
	save_session_wishlist_ids,
	sync_user_wishlist_to_session,
)

from .forms import ProductForm, ProductReviewForm
from .models import Category, Product, ProductReview, WishlistItem

# Create your views here.


def _sync_wishlist_for_authenticated_user(request):
	if not request.user.is_authenticated:
		return
	merge_session_wishlist_into_user(request, request.user)
	sync_user_wishlist_to_session(request, request.user)


def _score_product(query, product):
	query_text = query.lower().strip()
	name = product.name.lower()
	artisan = product.artisan.username.lower()
	category = (product.category.name.lower() if product.category else "")
	combined = f"{name} {artisan} {category}"

	if not query_text:
		return 0

	contains_bonus = 30 if query_text in combined else 0
	startswith_bonus = 40 if name.startswith(query_text) else 0
	fuzzy_name = int(SequenceMatcher(None, query_text, name).ratio() * 100)
	fuzzy_combined = int(SequenceMatcher(None, query_text, combined).ratio() * 80)
	return contains_bonus + startswith_bonus + max(fuzzy_name, fuzzy_combined)


class ProductListView(ListView):
	template_name = "products/product_list.html"
	context_object_name = "products"

	def get_queryset(self):
		queryset = Product.objects.filter(is_active=True).select_related("artisan", "category")
		search_query = self.request.GET.get("q", "").strip()
		category_slug = self.request.GET.get("category", "").strip()

		if search_query:
			queryset = queryset.filter(
				Q(name__icontains=search_query)
				| Q(description__icontains=search_query)
				| Q(artisan__username__icontains=search_query)
				| Q(category__name__icontains=search_query)
			)

		if category_slug:
			queryset = queryset.filter(category__slug=category_slug)

		if search_query:
			ranked = sorted(
				list(queryset),
				key=lambda product: _score_product(search_query, product),
				reverse=True,
			)
			return ranked

		return queryset

	def get_context_data(self, **kwargs):
		_sync_wishlist_for_authenticated_user(self.request)
		context = super().get_context_data(**kwargs)
		context["categories"] = Category.objects.all()
		context["wishlist_ids"] = get_session_wishlist_ids(self.request)
		return context


class ProductDetailView(DetailView):
	model = Product
	template_name = "products/product_detail.html"
	context_object_name = "product"

	def get_context_data(self, **kwargs):
		_sync_wishlist_for_authenticated_user(self.request)
		context = super().get_context_data(**kwargs)
		product = self.object
		context["reviews"] = product.reviews.filter(is_approved=True, is_flagged_spam=False).select_related("user")
		context["review_form"] = ProductReviewForm()
		context["can_edit"] = self.request.user.is_authenticated and self.request.user == product.artisan
		context["is_in_wishlist"] = str(product.id) in get_session_wishlist_ids(self.request)
		return context


class ArtisanStorefrontView(DetailView):
	model = User
	template_name = "products/storefront.html"
	context_object_name = "artisan"
	slug_field = "username"
	slug_url_kwarg = "username"

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		artisan = self.object
		context["profile"] = get_object_or_404(ArtisanProfile, user=artisan)
		context["products"] = Product.objects.filter(artisan=artisan, is_active=True)
		return context


class ProductCreateView(LoginRequiredMixin, UserPassesTestMixin, CreateView):
	model = Product
	form_class = ProductForm
	template_name = "products/product_form.html"

	def test_func(self):
		return ArtisanProfile.objects.filter(user=self.request.user).exists()

	def form_valid(self, form):
		form.instance.artisan = self.request.user
		messages.success(self.request, "Product published successfully.")
		return super().form_valid(form)

	def get_success_url(self):
		return reverse("products:detail", kwargs={"slug": self.object.slug})

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context["page_title"] = "Create Product"
		return context


class ProductUpdateView(LoginRequiredMixin, UserPassesTestMixin, UpdateView):
	model = Product
	form_class = ProductForm
	template_name = "products/product_form.html"

	def test_func(self):
		return self.get_object().artisan == self.request.user

	def get_success_url(self):
		return reverse("products:detail", kwargs={"slug": self.object.slug})

	def get_context_data(self, **kwargs):
		context = super().get_context_data(**kwargs)
		context["page_title"] = "Edit Product"
		return context


@login_required
def add_review(request, slug):
	product = get_object_or_404(Product, slug=slug)

	if request.method != "POST":
		return redirect("products:detail", slug=product.slug)

	one_hour_ago = timezone.now() - timezone.timedelta(hours=1)
	recent_count = ProductReview.objects.filter(user=request.user, updated_at__gte=one_hour_ago).count()
	if recent_count >= 5:
		messages.error(request, "You have submitted too many reviews recently. Please try again later.")
		return redirect("products:detail", slug=product.slug)

	form = ProductReviewForm(request.POST)
	if form.is_valid():
		ProductReview.objects.update_or_create(
			product=product,
			user=request.user,
			defaults={
				"rating": form.cleaned_data["rating"],
				"comment": form.cleaned_data["comment"],
				"is_approved": True,
				"is_flagged_spam": False,
			},
		)
		messages.success(request, "Your review has been saved.")
	else:
		messages.error(request, "Please provide a valid review.")

	return redirect("products:detail", slug=product.slug)


def wishlist_view(request):
	_sync_wishlist_for_authenticated_user(request)
	wishlist_ids = get_session_wishlist_ids(request)
	products = Product.objects.filter(id__in=wishlist_ids, is_active=True).select_related("artisan", "category")
	return render(request, "products/wishlist.html", {"products": products})


def add_to_wishlist(request, slug):
	is_ajax = request.headers.get("x-requested-with") == "XMLHttpRequest"

	if request.method != "POST":
		if is_ajax:
			return JsonResponse({"ok": False, "error": "Invalid method"}, status=405)
		return redirect("products:detail", slug=slug)

	product = get_object_or_404(Product, slug=slug, is_active=True)
	wishlist_ids = get_session_wishlist_ids(request)
	wishlist_ids.add(str(product.id))
	save_session_wishlist_ids(request, wishlist_ids)
	if request.user.is_authenticated:
		WishlistItem.objects.get_or_create(user=request.user, product=product)
		sync_user_wishlist_to_session(request, request.user)
	if is_ajax:
		return JsonResponse({"ok": True, "product_id": product.id, "in_wishlist": True})
	messages.success(request, f"{product.name} added to wishlist.")

	next_url = request.POST.get("next")
	return redirect(next_url or "products:wishlist")


def remove_from_wishlist(request, slug):
	is_ajax = request.headers.get("x-requested-with") == "XMLHttpRequest"

	if request.method != "POST":
		if is_ajax:
			return JsonResponse({"ok": False, "error": "Invalid method"}, status=405)
		return redirect("products:wishlist")

	product = get_object_or_404(Product, slug=slug)
	wishlist_ids = get_session_wishlist_ids(request)
	wishlist_ids.discard(str(product.id))
	save_session_wishlist_ids(request, wishlist_ids)
	if request.user.is_authenticated:
		WishlistItem.objects.filter(user=request.user, product=product).delete()
		sync_user_wishlist_to_session(request, request.user)
	if is_ajax:
		return JsonResponse({"ok": True, "product_id": product.id, "in_wishlist": False})
	messages.info(request, f"{product.name} removed from wishlist.")
	next_url = request.POST.get("next")
	return redirect(next_url or "products:wishlist")


def smart_search_suggestions(request):
	query = request.GET.get("q", "").strip()
	if not query:
		return JsonResponse({"ok": True, "results": []})

	base_queryset = Product.objects.filter(is_active=True).select_related("artisan", "category")
	filtered = base_queryset.filter(
		Q(name__icontains=query)
		| Q(description__icontains=query)
		| Q(artisan__username__icontains=query)
		| Q(category__name__icontains=query)
	)

	ranked = sorted(list(filtered)[:120], key=lambda product: _score_product(query, product), reverse=True)
	results = [
		{
			"name": product.name,
			"slug": product.slug,
			"artisan": product.artisan.username,
			"price": str(product.price),
		}
		for product in ranked[:8]
	]

	return JsonResponse({"ok": True, "results": results})
