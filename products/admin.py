from django.contrib import admin

from .models import Category, Product, ProductReview, WishlistItem

# Register your models here.


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
	list_display = ("name", "slug")
	search_fields = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
	list_display = (
		"name",
		"artisan",
		"category",
		"price",
		"stock_quantity",
		"is_active",
		"created_at",
	)
	list_filter = ("is_active", "category", "created_at")
	search_fields = ("name", "artisan__username")
	prepopulated_fields = {"slug": ("name",)}


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
	list_display = ("product", "user", "rating", "is_approved", "is_flagged_spam", "created_at")
	list_filter = ("rating", "is_approved", "is_flagged_spam", "created_at")
	search_fields = ("product__name", "user__username")
	actions = ("approve_reviews", "flag_as_spam")

	@admin.action(description="Approve selected reviews")
	def approve_reviews(self, request, queryset):
		queryset.update(is_approved=True, is_flagged_spam=False)

	@admin.action(description="Flag selected reviews as spam")
	def flag_as_spam(self, request, queryset):
		queryset.update(is_approved=False, is_flagged_spam=True)


@admin.register(WishlistItem)
class WishlistItemAdmin(admin.ModelAdmin):
	list_display = ("user", "product", "created_at")
	search_fields = ("user__username", "product__name")
	list_filter = ("created_at",)
