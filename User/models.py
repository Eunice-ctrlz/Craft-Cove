from django.db import models


# Create your models here.
class ArtisanProfile(models.Model):
    class Roles(models.TextChoices):
        ARTISAN = "artisan", "Artisan"

    user = models.OneToOneField('auth.User', on_delete=models.CASCADE)
    bio = models.TextField(blank=True)
    website = models.URLField(blank=True)
    role = models.CharField(max_length=20, choices=Roles.choices, default=Roles.ARTISAN)
    location_name = models.CharField(max_length=120, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    weekly_capacity = models.PositiveIntegerField(default=0)
    current_week_committed = models.PositiveIntegerField(default=0)


    def __str__(self):
        return self.user.username


class CustomerProfile(models.Model):
    class Roles(models.TextChoices):
        CUSTOMER = "customer", "Customer"

    user = models.OneToOneField('auth.User', on_delete=models.CASCADE)
    address = models.TextField(blank=True)
    phone_number = models.CharField(max_length=15, blank=True)
    email = models.EmailField(blank=True)
    role = models.CharField(max_length=20, choices=Roles.choices, default=Roles.CUSTOMER)


    def __str__(self):
        return self.user.username


class UserSettings(models.Model):
    user = models.OneToOneField('auth.User', on_delete=models.CASCADE)
    receive_newsletters = models.BooleanField(default=True)
    dark_mode = models.BooleanField(default=False)


    def __str__(self):
        return f"Settings for {self.user.username}"