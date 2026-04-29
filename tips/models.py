import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Tip(models.Model):
    CONFIDENCE_CHOICES = [(i, str(i)) for i in range(1, 6)]
    TYPE_CHOICES = [('free', _('Free')), ('paid', _('Paid'))]
    STATUS_CHOICES = [
        ('pending', _('Pending')), ('won', _('Won')),
        ('lost', _('Lost')), ('void', _('Void')),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    match = models.ForeignKey(
        'sports.Match', on_delete=models.CASCADE, related_name='tips',
        verbose_name=_('match'),
    )
    market_type = models.CharField(_('market type'), max_length=30)
    prediction = models.CharField(_('prediction'), max_length=200)
    odds = models.DecimalField(_('odds'), max_digits=8, decimal_places=3)
    confidence = models.PositiveSmallIntegerField(
        _('confidence'), choices=CONFIDENCE_CHOICES, default=3,
    )
    tip_type = models.CharField(_('tip type'), max_length=10, choices=TYPE_CHOICES, default='free')
    price = models.DecimalField(
        _('price'), max_digits=12, decimal_places=2, default=0,
    )
    analyst_name = models.CharField(_('analyst'), max_length=100, blank=True)
    reasoning = models.TextField(_('reasoning'), blank=True)
    status = models.CharField(_('status'), max_length=10, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tips'
        verbose_name = _('tip')
        verbose_name_plural = _('tips')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.match} — {self.prediction} ({self.tip_type})'


class TipPurchase(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tip_purchases',
    )
    tip = models.ForeignKey(Tip, on_delete=models.CASCADE, related_name='purchases')
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    is_free_unlock = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'tip_purchases'
        unique_together = [('user', 'tip')]
        ordering = ['-created_at']

    def __str__(self):
        label = 'free' if self.is_free_unlock else f'TZS {self.amount_paid}'
        return f'{self.user} → {self.tip} [{label}]'


class TipBundle(models.Model):
    """Tracks each user's progress toward a free tip (buy N paid tips → get 1 free)."""
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tip_bundle',
    )
    paid_tips_count = models.PositiveIntegerField(default=0)
    free_tips_earned = models.PositiveIntegerField(default=0)
    free_tips_used = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'tip_bundles'

    @property
    def free_tips_available(self):
        return self.free_tips_earned - self.free_tips_used

    @property
    def tips_until_next_free(self):
        per_free = getattr(settings, 'TIPS_PER_FREE_TIP', 3)
        progress = self.paid_tips_count % per_free
        return per_free - progress

    def __str__(self):
        return f'{self.user}: {self.paid_tips_count} paid, {self.free_tips_available} free available'
