from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import ArtisanProfile, CustomerProfile


class MarketplaceUserCreationForm(UserCreationForm):
    ROLE_CHOICES = (
        (ArtisanProfile.Roles.ARTISAN, "Artisan"),
        (CustomerProfile.Roles.CUSTOMER, "Customer"),
    )

    email = forms.EmailField(required=True)
    role = forms.ChoiceField(choices=ROLE_CHOICES)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "password1", "password2", "role")


class MarketplaceAuthenticationForm(AuthenticationForm):
    username = forms.CharField(max_length=150)


class ArtisanProfileForm(forms.ModelForm):
    class Meta:
        model = ArtisanProfile
        fields = (
            "bio",
            "website",
            "location_name",
            "latitude",
            "longitude",
            "weekly_capacity",
            "current_week_committed",
        )


class CustomerProfileForm(forms.ModelForm):
    class Meta:
        model = CustomerProfile
        fields = ("address", "phone_number", "email")
