from rest_framework import serializers
from .models import Country, Sport, League, Competition, Team, Match, Market, Selection, OddsHistory


class CountrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Country
        fields = ['id', 'name', 'code', 'flag_url']


class SportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sport
        fields = ['id', 'name', 'slug', 'sport_type', 'icon']


class LeagueSerializer(serializers.ModelSerializer):
    country = CountrySerializer(read_only=True)
    sport = SportSerializer(read_only=True)

    class Meta:
        model = League
        fields = ['id', 'name', 'slug', 'country', 'sport', 'logo_url', 'priority']


class CompetitionSerializer(serializers.ModelSerializer):
    league = LeagueSerializer(read_only=True)

    class Meta:
        model = Competition
        fields = ['id', 'name', 'slug', 'country', 'logo_url', 'priority', 'league']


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
    primary_market = serializers.SerializerMethodField()
    market_count = serializers.SerializerMethodField()

    _PRIMARY = {'basketball': 'moneyline', 'tennis': 'match_winner', 'hockey': '1x2'}

    def get_primary_market(self, obj):
        sport = getattr(getattr(obj.competition, 'sport', None), 'slug', 'football')
        want = self._PRIMARY.get(sport, '1x2')
        markets = list(obj.markets.all())
        market = (
            next((m for m in markets if m.market_type == want and m.status == 'open'), None)
            or next((m for m in markets if m.status == 'open'), None)
        )
        return MarketSerializer(market).data if market else None

    def get_market_count(self, obj):
        return len([m for m in obj.markets.all() if m.status == 'open'])

    class Meta:
        model = Match
        fields = [
            'id', 'competition', 'home_team', 'away_team', 'kickoff_at',
            'status', 'minute', 'score_home', 'score_away', 'score_display',
            'primary_market', 'market_count',
        ]


class MatchDetailSerializer(MatchListSerializer):
    markets = MarketSerializer(many=True, read_only=True)

    class Meta(MatchListSerializer.Meta):
        fields = MatchListSerializer.Meta.fields + ['markets']


class OddsHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = OddsHistory
        fields = ['odds', 'effective_at']
