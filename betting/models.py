import uuid
from django.conf import settings
from django.db import models, transaction
from django.utils import timezone
from decimal import Decimal


class Ticket(models.Model):
    SLIP_SINGLE = 'single'
    SLIP_ACCUMULATOR = 'accumulator'
    SLIP_SYSTEM = 'system'
    SLIP_CHOICES = [
        ('single', 'Single'), ('accumulator', 'Accumulator'), ('system', 'System'),
    ]

    STATUS_OPEN = 'open'
    STATUS_WON = 'won'
    STATUS_LOST = 'lost'
    STATUS_VOID = 'void'
    STATUS_CASHED_OUT = 'cashed_out'
    STATUS_CASHED_OUT_PARTIAL = 'cashed_out_partial'
    STATUS_CHOICES = [
        ('open', 'Open'), ('won', 'Won'), ('lost', 'Lost'), ('void', 'Void'),
        ('cashed_out', 'Cashed Out'), ('cashed_out_partial', 'Partially Cashed Out'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tickets'
    )
    slip_type = models.CharField(max_length=15, choices=SLIP_CHOICES)
    total_stake = models.DecimalField(max_digits=18, decimal_places=2)
    potential_return = models.DecimalField(max_digits=18, decimal_places=2)
    actual_return = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    cashout_offer = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    bonus_used = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    odds_acceptance = models.CharField(
        max_length=20,
        choices=[('any', 'Accept Any'), ('higher', 'Higher Only'), ('ask', 'Always Ask')],
        default='ask',
    )
    idempotency_key = models.CharField(max_length=200, unique=True, default=uuid.uuid4)
    placed_at = models.DateTimeField(default=timezone.now)
    settled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'tickets'
        ordering = ['-placed_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['placed_at']),
        ]

    def __str__(self):
        return f'Ticket {self.id} [{self.status}] stake={self.total_stake}'

    def compute_potential_return(self):
        legs = self.legs.all()
        combined_odds = Decimal('1')
        for leg in legs:
            combined_odds *= leg.odds_at_placement
        return (self.total_stake * combined_odds).quantize(Decimal('0.01'))


class TicketLeg(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'), ('won', 'Won'), ('lost', 'Lost'), ('void', 'Void'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='legs')
    match = models.ForeignKey('sports.Match', on_delete=models.CASCADE)
    market = models.ForeignKey('sports.Market', on_delete=models.CASCADE)
    selection = models.ForeignKey('sports.Selection', on_delete=models.CASCADE)
    selection_name = models.CharField(max_length=200)
    market_name = models.CharField(max_length=200)
    match_name = models.CharField(max_length=300)
    odds_at_placement = models.DecimalField(max_digits=8, decimal_places=3)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')

    class Meta:
        db_table = 'ticket_legs'

    def __str__(self):
        return f'{self.match_name} | {self.market_name}: {self.selection_name} @ {self.odds_at_placement}'


class Settlement(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name='settlements')
    outcome = models.CharField(max_length=10)  # won / lost / void / cashout
    result_source = models.CharField(max_length=50, blank=True)
    result_event_id = models.CharField(max_length=200, blank=True)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    is_reversal = models.BooleanField(default=False)
    reversal_of = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL, related_name='reversals'
    )
    settled_by = models.CharField(max_length=100, default='automated')
    settled_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'settlements'
        ordering = ['-settled_at']
