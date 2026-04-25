import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone


class Promotion(models.Model):
    TYPE_WELCOME = 'welcome'
    TYPE_RELOAD = 'reload'
    TYPE_FREEBETS = 'free_bets'
    TYPE_CHOICES = [
        ('welcome', 'Welcome'), ('reload', 'Reload'), ('free_bets', 'Free Bets'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    promo_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    min_deposit = models.DecimalField(max_digits=18, decimal_places=2)
    bonus_amount = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    bonus_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    max_bonus = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    wagering_multiplier = models.DecimalField(max_digits=5, decimal_places=2, default=5)
    min_odds = models.DecimalField(max_digits=6, decimal_places=3, default='1.500')
    max_cashout = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    eligible_market_types = models.JSONField(default=list)
    version = models.PositiveIntegerField(default=1)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name='created_promos'
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'promotions'

    def __str__(self):
        return self.name


class BonusGrant(models.Model):
    STATUS_ACTIVE = 'active'
    STATUS_COMPLETED = 'completed'
    STATUS_FORFEITED = 'forfeited'
    STATUS_EXPIRED = 'expired'
    STATUS_CHOICES = [
        ('active', 'Active'), ('completed', 'Completed'),
        ('forfeited', 'Forfeited'), ('expired', 'Expired'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='bonus_grants'
    )
    promotion = models.ForeignKey(Promotion, on_delete=models.CASCADE, related_name='grants')
    promo_version = models.PositiveIntegerField()
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    wagering_required = models.DecimalField(max_digits=18, decimal_places=2)
    wagering_progress = models.DecimalField(max_digits=18, decimal_places=2, default=0)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='active')
    expires_at = models.DateTimeField()
    granted_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'bonus_grants'
        ordering = ['-granted_at']

    def __str__(self):
        return f'{self.user} — {self.promotion.name} [{self.status}]'

    @property
    def wagering_remaining(self):
        return max(self.wagering_required - self.wagering_progress, 0)

    @property
    def is_wagering_complete(self):
        return self.wagering_progress >= self.wagering_required
