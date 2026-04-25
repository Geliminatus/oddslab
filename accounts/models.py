import uuid
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.db import models
from django.utils import timezone


class UserManager(BaseUserManager):
    def create_user(self, phone, email, password=None, **extra):
        if not phone:
            raise ValueError('Phone is required')
        email = self.normalize_email(email)
        user = self.model(phone=phone, email=email, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, email, password, **extra):
        extra.setdefault('is_staff', True)
        extra.setdefault('is_superuser', True)
        extra.setdefault('kyc_tier', 2)
        extra.setdefault('status', 'active')
        return self.create_user(phone, email, password, **extra)


class User(AbstractBaseUser, PermissionsMixin):
    KYC_TIER_0, KYC_TIER_1, KYC_TIER_2 = 0, 1, 2
    KYC_TIER_CHOICES = [(0, 'Unverified'), (1, 'Basic'), (2, 'Full KYC')]

    STATUS_PENDING = 'pending'
    STATUS_ACTIVE = 'active'
    STATUS_SUSPENDED = 'suspended'
    STATUS_SELF_EXCLUDED = 'self_excluded'
    STATUS_CHOICES = [
        ('pending', 'Pending'), ('active', 'Active'),
        ('suspended', 'Suspended'), ('self_excluded', 'Self-Excluded'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    phone = models.CharField(max_length=20, unique=True)
    email = models.EmailField(unique=True)
    date_of_birth = models.DateField(null=True)
    kyc_tier = models.SmallIntegerField(choices=KYC_TIER_CHOICES, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    preferred_language = models.CharField(max_length=2, default='en')
    phone_verified = models.BooleanField(default=False)
    email_verified = models.BooleanField(default=False)
    totp_enabled = models.BooleanField(default=False)
    totp_secret = models.CharField(max_length=64, blank=True)
    failed_login_count = models.SmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    last_login_at = models.DateTimeField(null=True, blank=True)

    USERNAME_FIELD = 'phone'
    REQUIRED_FIELDS = ['email']
    objects = UserManager()

    class Meta:
        db_table = 'users'

    def __str__(self):
        return f'{self.phone} ({self.email})'

    @property
    def is_locked(self):
        return bool(self.locked_until and self.locked_until > timezone.now())

    def record_failed_login(self):
        self.failed_login_count += 1
        if self.failed_login_count >= 5:
            self.locked_until = timezone.now() + timezone.timedelta(minutes=15)
            self.failed_login_count = 0
        self.save(update_fields=['failed_login_count', 'locked_until'])

    def clear_failed_logins(self):
        self.failed_login_count = 0
        self.locked_until = None
        self.save(update_fields=['failed_login_count', 'locked_until'])


class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    full_name = models.CharField(max_length=200, blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    id_document_type = models.CharField(max_length=50, blank=True)
    id_document_number = models.CharField(max_length=100, blank=True)
    marketing_email = models.BooleanField(default=True)
    marketing_sms = models.BooleanField(default=True)
    marketing_push = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'user_profiles'


class KycCase(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'), ('approved', 'Approved'),
        ('rejected', 'Rejected'), ('referred', 'Referred'),
    ]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='kyc_cases')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    provider_case_id = models.CharField(max_length=200, blank=True)
    reviewer = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name='reviewed_cases'
    )
    decision_at = models.DateTimeField(null=True, blank=True)
    decision_reason = models.TextField(blank=True)
    retry_count = models.SmallIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'kyc_cases'
        ordering = ['-created_at']


class Device(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='devices')
    device_fingerprint = models.CharField(max_length=500)
    push_token = models.CharField(max_length=500, blank=True)
    user_agent = models.TextField(blank=True)
    last_ip = models.GenericIPAddressField(null=True, blank=True)
    last_seen = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'devices'


class OtpCode(models.Model):
    PURPOSE_CHOICES = [('phone', 'Phone'), ('email', 'Email')]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='otp_codes')
    purpose = models.CharField(max_length=10, choices=PURPOSE_CHOICES)
    code = models.CharField(max_length=6)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'otp_codes'
