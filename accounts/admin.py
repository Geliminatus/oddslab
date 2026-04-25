from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, UserProfile, KycCase, Device

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['phone', 'email', 'kyc_tier', 'status', 'phone_verified', 'email_verified', 'created_at']
    list_filter = ['kyc_tier', 'status', 'phone_verified', 'email_verified']
    search_fields = ['phone', 'email']
    fieldsets = (
        (None, {'fields': ('phone', 'email', 'password')}),
        ('Info', {'fields': ('date_of_birth', 'kyc_tier', 'status', 'preferred_language')}),
        ('Verification', {'fields': ('phone_verified', 'email_verified', 'totp_enabled')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
    )
    ordering = ['-created_at']

admin.register(UserProfile)(admin.ModelAdmin)
admin.register(KycCase)(admin.ModelAdmin)
