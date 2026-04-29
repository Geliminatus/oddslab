from django.contrib import admin
from .models import Tip, TipPurchase, TipBundle


@admin.register(Tip)
class TipAdmin(admin.ModelAdmin):
    list_display = ['match', 'prediction', 'odds', 'confidence', 'tip_type', 'price', 'status', 'created_at']
    list_filter = ['tip_type', 'status', 'confidence']
    search_fields = ['prediction', 'match__home_team__name', 'match__away_team__name']


@admin.register(TipPurchase)
class TipPurchaseAdmin(admin.ModelAdmin):
    list_display = ['user', 'tip', 'amount_paid', 'is_free_unlock', 'created_at']
    list_filter = ['is_free_unlock']


@admin.register(TipBundle)
class TipBundleAdmin(admin.ModelAdmin):
    list_display = ['user', 'paid_tips_count', 'free_tips_earned', 'free_tips_used']
