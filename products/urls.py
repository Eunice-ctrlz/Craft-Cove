from django.urls import path

from . import views

app_name = "products"

urlpatterns = [
    path("", views.ProductListView.as_view(), name="list"),
    path("smart-search/", views.smart_search_suggestions, name="smart_search"),
    path("wishlist/", views.wishlist_view, name="wishlist"),
    path("wishlist/add/<slug:slug>/", views.add_to_wishlist, name="add_to_wishlist"),
    path("wishlist/remove/<slug:slug>/", views.remove_from_wishlist, name="remove_from_wishlist"),
    path("create/", views.ProductCreateView.as_view(), name="create"),
    path("<slug:slug>/", views.ProductDetailView.as_view(), name="detail"),
    path("<slug:slug>/edit/", views.ProductUpdateView.as_view(), name="edit"),
    path("<slug:slug>/review/", views.add_review, name="add_review"),
    path("artisan/<str:username>/", views.ArtisanStorefrontView.as_view(), name="storefront"),
]
