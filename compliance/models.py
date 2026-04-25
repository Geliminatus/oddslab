import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone


class ComplianceCase(models.Model):
    TYPE_KYC = 'kyc'
    TYPE_AML = 'aml'
    TYPE_RG = 'rg'
    TYPE_FRAUD = 'fraud'
    TYPE_CHOICES = [('kyc', 'KYC'), ('aml', 'AML'), ('rg', 'RG'), ('fraud', 'Fraud')]

    STATUS_CHOICES = [
        ('open', 'Open'), ('in_review', 'In Review'), ('closed', 'Closed'), ('escalated', 'Escalated'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='compliance_cases'
    )
    case_type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='open')
    evidence = models.JSONField(default=dict)
    sla_due_at = models.DateTimeField(null=True, blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='assigned_cases'
    )
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'compliance_cases'
        ordering = ['-created_at']


class CaseDecision(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    case = models.ForeignKey(ComplianceCase, on_delete=models.CASCADE, related_name='decisions')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    decision = models.CharField(max_length=50)
    reason = models.TextField()
    made_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'case_decisions'
        ordering = ['-made_at']


class AuditLog(models.Model):
    """Immutable append-only audit trail for all privileged actions."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name='audit_actions'
    )
    action = models.CharField(max_length=100)
    target_model = models.CharField(max_length=100, blank=True)
    target_id = models.CharField(max_length=200, blank=True)
    before_state = models.JSONField(null=True, blank=True)
    after_state = models.JSONField(null=True, blank=True)
    reason = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    device_fingerprint = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'audit_logs'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['actor', 'created_at']),
            models.Index(fields=['target_model', 'target_id']),
        ]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError('AuditLog entries are immutable — create a new entry instead.')
        super().save(*args, **kwargs)


class SarReport(models.Model):
    STATUS_CHOICES = [('draft', 'Draft'), ('submitted', 'Submitted'), ('acknowledged', 'Acknowledged')]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    compliance_case = models.ForeignKey(ComplianceCase, null=True, on_delete=models.SET_NULL)
    narrative = models.TextField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='draft')
    submitted_at = models.DateTimeField(null=True, blank=True)
    reference = models.CharField(max_length=200, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='created_sars'
    )
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'sar_reports'
        ordering = ['-created_at']
