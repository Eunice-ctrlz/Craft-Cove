from django.contrib import admin

from .models import Cart, CartItem, Order, OrderItem

# Register your models here.


class CartItemInline(admin.TabularInline):
	model = CartItem
	extra = 0


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
	list_display = ("user", "created_at", "updated_at")
	inlines = [CartItemInline]


class OrderItemInline(admin.TabularInline):
	model = OrderItem
	extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
	list_display = ("id", "customer", "status", "total_amount", "created_at")
	list_filter = ("status", "created_at")
	search_fields = ("customer__username",)
	inlines = [OrderItemInline]
