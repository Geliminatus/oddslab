import uuid
from django.db import models
from django.conf import settings
from django.utils import timezone


class LedgerEntry(models.Model):
    """Append-only double-entry ledger. Balances are always derived from entries."""
    ACCOUNT_CASH = 'cash'
    ACCOUNT_BONUS = 'bonus'
    ACCOUNT_PENDING = 'pending'
    ACCOUNT_CHOICES = [
        ('cash', 'Cash'), ('bonus', 'Bonus'), ('pending', 'Pending'),
    ]

    DIRECTION_CREDIT = 'credit'
    DIRECTION_DEBIT = 'debit'
    DIRECTION_CHOICES = [('credit', 'Credit'), ('debit', 'Debit')]

    TYPE_DEPOSIT = 'deposit'
    TYPE_WITHDRAWAL = 'withdrawal'
    TYPE_STAKE = 'stake'
    TYPE_SETTLEMENT = 'settlement'
    TYPE_BONUS = 'bonus'
    TYPE_ADJUSTMENT = 'adjustment'
    TYPE_CASHOUT = 'cashout'
    TYPE_CHOICES = [
        ('deposit', 'Deposit'), ('withdrawal', 'Withdrawal'), ('stake', 'Stake'),
        ('settlement', 'Settlement'), ('bonus', 'Bonus'),
        ('adjustment', 'Adjustment'), ('cashout', 'Cashout'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='ledger_entries'
    )
    account = models.CharField(max_length=10, choices=ACCOUNT_CHOICES)
    direction = models.CharField(max_length=6, choices=DIRECTION_CHOICES)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=3, default='TZS')
    entry_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    reference = models.CharField(max_length=200, blank=True)  # provider tx / ticket id / bonus id
    idempotency_key = models.CharField(max_length=200, unique=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'ledger_entries'
        ordering = ['-created_at']
        indexes = [models.Index(fields=['user', 'created_at'])]

    def __str__(self):
        return f'{self.direction} {self.amount} {self.currency} [{self.entry_type}] for {self.user_id}'


class DepositRequest(models.Model):
    METHOD_MPESA = 'mpesa'
    METHOD_AIRTEL = 'airtel_money'
    METHOD_TIGO = 'tigo_pesa'
    METHOD_CARD = 'card'
    METHOD_BANK = 'bank'
    METHOD_CHOICES = [
        ('mpesa', 'M-Pesa'), ('airtel_money', 'Airtel Money'),
        ('tigo_pesa', 'Tigo Pesa / Mixx'), ('card', 'Card'), ('bank', 'Bank Transfer'),
    ]

    STATUS_PENDING = 'pending'
    STATUS_PROCESSING = 'processing'
    STATUS_COMPLETED = 'completed'
    STATUS_FAILED = 'failed'
    STATUS_CHOICES = [
        ('pending', 'Pending'), ('processing', 'Processing'),
        ('completed', 'Completed'), ('failed', 'Failed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='deposit_requests'
    )
    method = models.CharField(max_length=20, choices=METHOD_CHOICES)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=3, default='TZS')
    provider_reference = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    failure_reason = models.TextField(blank=True)
    idempotency_key = models.CharField(max_length=200, unique=True, default=uuid.uuid4)
    created_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'deposit_requests'
        ordering = ['-created_at']


class WithdrawalRequest(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_HOLD = 'hold'
    STATUS_APPROVED = 'approved'
    STATUS_PROCESSING = 'processing'
    STATUS_COMPLETED = 'completed'
    STATUS_FAILED = 'failed'
    STATUS_REJECTED = 'rejected'
    STATUS_CHOICES = [
        ('pending', 'Pending'), ('hold', 'On Hold'), ('approved', 'Approved'),
        ('processing', 'Processing'), ('completed', 'Completed'),
        ('failed', 'Failed'), ('rejected', 'Rejected'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='withdrawal_requests'
    )
    method = models.CharField(max_length=20)
    amount = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=3, default='TZS')
    destination_number = models.CharField(max_length=30)
    provider_reference = models.CharField(max_length=200, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    risk_flags = models.JSONField(default=list, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='reviewed_withdrawals'
    )
    failure_reason = models.TextField(blank=True)
    idempotency_key = models.CharField(max_length=200, unique=True, default=uuid.uuid4)
    created_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'withdrawal_requests'
        ordering = ['-created_at']
