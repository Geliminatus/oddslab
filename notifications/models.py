import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone


class Notification(models.Model):
    CATEGORY_BET = 'bet_outcome'
    CATEGORY_PROMO = 'promotion'
    CATEGORY_MATCH = 'match_reminder'
    CATEGORY_SECURITY = 'security'
    CATEGORY_RG = 'rg'
    CATEGORY_ACCOUNT = 'account'
    CATEGORY_CHOICES = [
        ('bet_outcome', 'Bet Outcome'), ('promotion', 'Promotion'),
        ('match_reminder', 'Match Reminder'), ('security', 'Security'),
        ('rg', 'Responsible Gambling'), ('account', 'Account'),
    ]

    CHANNEL_PUSH = 'push'
    CHANNEL_EMAIL = 'email'
    CHANNEL_SMS = 'sms'
    CHANNEL_IN_APP = 'in_app'
    CHANNEL_CHOICES = [
        ('push', 'Push'), ('email', 'Email'), ('sms', 'SMS'), ('in_app', 'In-App'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'), ('sent', 'Sent'), ('delivered', 'Delivered'), ('failed', 'Failed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications'
    )
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    channel = models.CharField(max_length=10, choices=CHANNEL_CHOICES)
    title = models.CharField(max_length=200)
    body = models.TextField()
    payload = models.JSONField(default=dict)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['user', 'read', 'created_at'])]


class NotificationPreference(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notification_prefs'
    )
    category = models.CharField(max_length=20, choices=Notification.CATEGORY_CHOICES)
    channel = models.CharField(max_length=10, choices=Notification.CHANNEL_CHOICES)
    enabled = models.BooleanField(default=True)
    is_required = models.BooleanField(default=False)

    class Meta:
        db_table = 'notification_preferences'
        unique_together = [('user', 'category', 'channel')]
