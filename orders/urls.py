from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("cart/", views.cart_view, name="cart"),
    path("cart/budget/set/", views.set_budget_limit, name="set_budget_limit"),
    path("cart/budget/clear/", views.clear_budget_limit, name="clear_budget_limit"),
    path("cart/add/<slug:slug>/", views.add_to_cart, name="add_to_cart"),
    path("cart/update/<slug:slug>/", views.update_cart_item_quantity, name="update_cart_item_quantity"),
    path("cart/remove/<slug:slug>/", views.remove_cart_item, name="remove_cart_item"),
    path("checkout/", views.checkout_view, name="checkout"),
    path("history/", views.order_history, name="history"),
    path("artisan/queue/", views.artisan_order_queue, name="artisan_queue"),
    path("<int:order_id>/status/", views.update_order_status, name="update_status"),
    path("<int:order_id>/", views.order_detail, name="detail"),
]
