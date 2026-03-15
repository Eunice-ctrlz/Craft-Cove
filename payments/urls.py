from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path("daraja/callback/", views.daraja_callback, name="daraja_callback"),
]
