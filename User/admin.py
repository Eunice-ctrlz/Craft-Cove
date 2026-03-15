from django.contrib import admin
from .models import ArtisanProfile, CustomerProfile, UserSettings

# Register your models here.
@admin.register(ArtisanProfile)
class ArtisanProfileAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'role',
        'website',
        'location_name',
        'weekly_capacity',
        'current_week_committed',
    )
    list_filter = ('role',)
    search_fields = ('user__username', 'location_name')
    
@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'address', 'phone_number', 'email')
    list_filter = ('role',)
    search_fields = ('user__username', 'email', 'phone_number')


@admin.register(UserSettings)
class UserSettingsAdmin(admin.ModelAdmin):
    list_display = ('user', 'receive_newsletters', 'dark_mode')
    list_filter = ('receive_newsletters', 'dark_mode')