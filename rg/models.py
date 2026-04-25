import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone


class DepositLimit(models.Model):
    PERIOD_DAILY = 'daily'
    PERIOD_WEEKLY = 'weekly'
    PERIOD_MONTHLY = 'monthly'
    PERIOD_CHOICES = [('daily', 'Daily'), ('weekly', 'Weekly'), ('monthly', 'Monthly')]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='deposit_limits')
    period = models.CharField(max_length=10, choices=PERIOD_CHOICES)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    effective_from = models.DateTimeField(default=timezone.now)
    effective_until = models.DateTimeField(null=True, blank=True)
    previous_amount = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'deposit_limits'
        ordering = ['-created_at']


class SelfExclusion(models.Model):
    DURATION_24H = '24h'
    DURATION_7D = '7d'
    DURATION_30D = '30d'
    DURATION_6M = '6m'
    DURATION_INDEFINITE = 'indefinite'
    DURATION_CHOICES = [
        ('24h', '24 Hours'), ('7d', '7 Days'), ('30d', '30 Days'),
        ('6m', '6 Months'), ('indefinite', 'Indefinite'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='self_exclusions')
    duration = models.CharField(max_length=15, choices=DURATION_CHOICES)
    starts_at = models.DateTimeField(default=timezone.now)
    ends_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    reactivated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'self_exclusions'
        ordering = ['-starts_at']


class RealityCheck(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reality_checks')
    session_start = models.DateTimeField()
    shown_at = models.DateTimeField(default=timezone.now)
    session_duration_minutes = models.PositiveIntegerField()
    net_position = models.DecimalField(max_digits=18, decimal_places=2)
    action_taken = models.CharField(max_length=20, blank=True)  # continue / limit_set / break

    class Meta:
        db_table = 'reality_checks'
        ordering = ['-shown_at']


class RgAlert(models.Model):
    MARKER_RAPID_DEPOSIT = 'rapid_deposit'
    MARKER_LONG_SESSION = 'long_session'
    MARKER_LOSS_CHASING = 'loss_chasing'
    MARKER_CANCELLED_WITHDRAWAL = 'cancelled_withdrawal'
    MARKER_CHOICES = [
        ('rapid_deposit', 'Rapid Deposit Escalation'), ('long_session', 'Extended Session'),
        ('loss_chasing', 'Loss Chasing'), ('cancelled_withdrawal', 'Cancelled Withdrawal + Re-bet'),
    ]

    STATUS_CHOICES = [('open', 'Open'), ('reviewed', 'Reviewed'), ('closed', 'Closed')]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='rg_alerts')
    marker = models.CharField(max_length=30, choices=MARKER_CHOICES)
    evidence = models.JSONField(default=dict)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='open')
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='reviewed_rg_alerts'
    )
    action_taken = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'rg_alerts'
        ordering = ['-created_at']
