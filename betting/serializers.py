from decimal import Decimal
from rest_framework import serializers
from sports.models import Selection, Market, Match
from .models import Ticket, TicketLeg, Settlement


class BetLegInput(serializers.Serializer):
    selection_id = serializers.UUIDField()

    def validate_selection_id(self, value):
        try:
            sel = Selection.objects.select_related('market__match').get(id=value)
        except Selection.DoesNotExist:
            raise serializers.ValidationError('Selection not found.')
        if sel.is_suspended or sel.market.status != 'open':
            raise serializers.ValidationError(f'Selection "{sel.name}" is currently unavailable.')
        self._selection = sel
        return value


class PlaceBetSerializer(serializers.Serializer):
    legs = BetLegInput(many=True)
    stake = serializers.DecimalField(max_digits=18, decimal_places=2, min_value=Decimal('100'))
    odds_acceptance = serializers.ChoiceField(choices=['any', 'higher', 'ask'], default='ask')

    def validate_legs(self, legs):
        if len(legs) == 0:
            raise serializers.ValidationError('At least one selection required.')
        if len(legs) > 20:
            raise serializers.ValidationError('Maximum 20 legs per ticket.')
        return legs

    def validate(self, data):
        from wallet.views import get_balance
        user = self.context['request'].user
        if user.status == 'self_excluded':
            raise serializers.ValidationError('Your account is self-excluded.')
        balance = get_balance(user)
        if balance['cash'] < data['stake']:
            raise serializers.ValidationError('Insufficient cash balance.')
        return data


class TicketLegSerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketLeg
        fields = ['id', 'match_name', 'market_name', 'selection_name', 'odds_at_placement', 'status']


class TicketSerializer(serializers.ModelSerializer):
    legs = TicketLegSerializer(many=True, read_only=True)

    class Meta:
        model = Ticket
        fields = [
            'id', 'slip_type', 'total_stake', 'potential_return', 'actual_return',
            'status', 'cashout_offer', 'placed_at', 'settled_at', 'legs',
        ]


class CashoutSerializer(serializers.Serializer):
    accepted_amount = serializers.DecimalField(max_digits=18, decimal_places=2, required=False)
