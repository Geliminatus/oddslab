from rest_framework import serializers
from .models import DepositLimit, SelfExclusion


class DepositLimitSerializer(serializers.ModelSerializer):
    class Meta:
        model = DepositLimit
        fields = ['id', 'period', 'amount', 'effective_from', 'created_at']
        read_only_fields = ['id', 'effective_from', 'created_at']


class SelfExclusionSerializer(serializers.ModelSerializer):
    class Meta:
        model = SelfExclusion
        fields = ['id', 'duration', 'starts_at', 'ends_at', 'is_active']
        read_only_fields = ['id', 'starts_at', 'ends_at', 'is_active']
