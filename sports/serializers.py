from rest_framework import serializers
from .models import Sport, Competition, Team, Match, Market, Selection, OddsHistory


class SportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sport
        fields = ['id', 'name', 'slug']


class CompetitionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Competition
        fields = ['id', 'name', 'slug', 'country', 'logo_url', 'priority']


class TeamSerializer(serializers.ModelSerializer):
    class Meta:
        model = Team
        fields = ['id', 'name', 'short_name', 'logo_url']


class SelectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Selection
        fields = ['id', 'name', 'odds', 'is_suspended', 'result']


class MarketSerializer(serializers.ModelSerializer):
    selections = SelectionSerializer(many=True, read_only=True)

    class Meta:
        model = Market
        fields = ['id', 'market_type', 'name', 'status', 'specifier', 'selections']


class MatchListSerializer(serializers.ModelSerializer):
    home_team = TeamSerializer(read_only=True)
    away_team = TeamSerializer(read_only=True)
    competition = CompetitionSerializer(read_only=True)

    class Meta:
        model = Match
        fields = [
            'id', 'competition', 'home_team', 'away_team', 'kickoff_at',
            'status', 'minute', 'score_home', 'score_away', 'score_display',
        ]


class MatchDetailSerializer(MatchListSerializer):
    markets = MarketSerializer(many=True, read_only=True)

    class Meta(MatchListSerializer.Meta):
        fields = MatchListSerializer.Meta.fields + ['markets']


class OddsHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = OddsHistory
        fields = ['odds', 'effective_at']
