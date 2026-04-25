import random, string
from datetime import date
from django.utils import timezone
from rest_framework import serializers
from .models import User, UserProfile, KycCase, OtpCode


class RegisterSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=20)
    email = serializers.EmailField()
    password = serializers.CharField(min_length=8, write_only=True)
    date_of_birth = serializers.DateField()

    def validate_date_of_birth(self, value):
        today = date.today()
        age = today.year - value.year - ((today.month, today.day) < (value.month, value.day))
        if age < 18:
            raise serializers.ValidationError('You must be 18 or older to register.')
        return value

    def validate_phone(self, value):
        if User.objects.filter(phone=value).exists():
            raise serializers.ValidationError('This phone number is already registered.')
        return value

    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError('This email is already registered.')
        return value

    def create(self, validated_data):
        user = User.objects.create_user(
            phone=validated_data['phone'],
            email=validated_data['email'],
            password=validated_data['password'],
            date_of_birth=validated_data['date_of_birth'],
            status='active',
        )
        UserProfile.objects.create(user=user)
        self._send_otp(user, 'phone')
        self._send_otp(user, 'email')
        return user

    def _send_otp(self, user, purpose):
        code = ''.join(random.choices(string.digits, k=6))
        OtpCode.objects.create(
            user=user,
            purpose=purpose,
            code=code,
            expires_at=timezone.now() + timezone.timedelta(minutes=10),
        )
        # In production: send via SMS gateway / email provider
        print(f'[DEV] OTP for {user.phone} ({purpose}): {code}')


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            'id', 'phone', 'email', 'date_of_birth', 'kyc_tier', 'status',
            'preferred_language', 'phone_verified', 'email_verified',
            'totp_enabled', 'created_at', 'last_login_at',
        ]
        read_only_fields = ['id', 'kyc_tier', 'status', 'phone_verified', 'email_verified', 'created_at']


class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = ['full_name', 'address', 'city', 'marketing_email', 'marketing_sms', 'marketing_push']


class VerifyOtpSerializer(serializers.Serializer):
    purpose = serializers.ChoiceField(choices=['phone', 'email'])
    code = serializers.CharField(max_length=6)

    def validate(self, data):
        user = self.context['request'].user
        otp = OtpCode.objects.filter(
            user=user,
            purpose=data['purpose'],
            code=data['code'],
            used=False,
            expires_at__gt=timezone.now(),
        ).first()
        if not otp:
            raise serializers.ValidationError('Invalid or expired code.')
        data['otp'] = otp
        return data


class KycCaseSerializer(serializers.ModelSerializer):
    class Meta:
        model = KycCase
        fields = ['id', 'status', 'provider_case_id', 'decision_reason', 'retry_count', 'created_at']
        read_only_fields = fields
