from rest_framework import serializers
from .models import Tip, TipPurchase, TipBundle


class TipMatchSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    home_team_name = serializers.SerializerMethodField()
    away_team_name = serializers.SerializerMethodField()
    competition_name = serializers.SerializerMethodField()
    sport_slug = serializers.SerializerMethodField()
    kickoff_at = serializers.DateTimeField()
    status = serializers.CharField()

    def get_home_team_name(self, obj):
        return obj.home_team.name

    def get_away_team_name(self, obj):
        return obj.away_team.name

    def get_competition_name(self, obj):
        return obj.competition.name

    def get_sport_slug(self, obj):
        return obj.competition.sport.slug if obj.competition.sport_id else ''


class TipSerializer(serializers.ModelSerializer):
    match = TipMatchSerializer(read_only=True)
    is_purchased = serializers.SerializerMethodField()
    confidence_display = serializers.SerializerMethodField()

    class Meta:
        model = Tip
        fields = [
            'id', 'match', 'market_type', 'tip_type', 'odds', 'confidence',
            'confidence_display', 'price', 'status', 'analyst_name',
            'prediction', 'reasoning', 'is_purchased', 'created_at',
        ]

    def get_is_purchased(self, obj):
        request = self.context.get('request')
        if not request or not request.user.is_authenticated:
            return False
        return obj.purchases.filter(user=request.user).exists()

    def get_confidence_display(self, obj):
        return '★' * obj.confidence + '☆' * (5 - obj.confidence)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if instance.tip_type == 'paid' and not data.get('is_purchased'):
            data['prediction'] = None
            data['reasoning'] = None
        return data


class TipPurchaseSerializer(serializers.ModelSerializer):
    tip = TipSerializer(read_only=True)

    class Meta:
        model = TipPurchase
        fields = ['id', 'tip', 'amount_paid', 'is_free_unlock', 'created_at']


class TipBundleSerializer(serializers.ModelSerializer):
    free_tips_available = serializers.ReadOnlyField()
    tips_until_next_free = serializers.ReadOnlyField()

    class Meta:
        model = TipBundle
        fields = [
            'paid_tips_count', 'free_tips_earned', 'free_tips_used',
            'free_tips_available', 'tips_until_next_free', 'updated_at',
        ]
