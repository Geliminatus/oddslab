from decimal import Decimal
from rest_framework import serializers
from .models import LedgerEntry, DepositRequest, WithdrawalRequest


class LedgerEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = LedgerEntry
        fields = ['id', 'account', 'direction', 'amount', 'currency', 'entry_type', 'reference', 'created_at']


class DepositSerializer(serializers.Serializer):
    method = serializers.ChoiceField(choices=['mpesa', 'airtel_money', 'tigo_pesa', 'card', 'bank'])
    amount = serializers.DecimalField(max_digits=18, decimal_places=2, min_value=Decimal('500'))

    def validate(self, data):
        user = self.context['request'].user
        if user.kyc_tier < 1:
            raise serializers.ValidationError('You must verify your phone and email before depositing.')
        return data


class WithdrawalSerializer(serializers.Serializer):
    amount = serializers.DecimalField(max_digits=18, decimal_places=2, min_value=Decimal('1000'))
    method = serializers.ChoiceField(choices=['mpesa', 'airtel_money', 'tigo_pesa', 'card', 'bank'])
    destination_number = serializers.CharField(max_length=30)

    def validate(self, data):
        user = self.context['request'].user
        if user.kyc_tier < 2:
            raise serializers.ValidationError('Full KYC required for withdrawals.')
        return data


class DepositRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = DepositRequest
        fields = ['id', 'method', 'amount', 'currency', 'status', 'provider_reference', 'created_at', 'completed_at']


class WithdrawalRequestSerializer(serializers.ModelSerializer):
    class Meta:
        model = WithdrawalRequest
        fields = ['id', 'method', 'amount', 'currency', 'destination_number', 'status', 'created_at', 'completed_at']
