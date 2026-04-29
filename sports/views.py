from datetime import timedelta

from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Country, Sport, League, Competition, Match, Market, Selection, OddsHistory
from .serializers import (
    CountrySerializer, SportSerializer, LeagueSerializer,
    CompetitionSerializer, MatchListSerializer, MatchDetailSerializer,
    MarketSerializer, OddsHistorySerializer,
)


class SportListView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = SportSerializer
    queryset = Sport.objects.filter(is_active=True).order_by('priority', 'name')
    pagination_class = None


class CountryListView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = CountrySerializer
    pagination_class = None

    def get_queryset(self):
        qs = Country.objects.filter(is_active=True)
        sport = self.request.query_params.get('sport')
        if sport:
            qs = qs.filter(leagues__sport__slug=sport, leagues__is_active=True).distinct()
        return qs.order_by('name')


class LeagueListView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = LeagueSerializer
    pagination_class = None

    def get_queryset(self):
        qs = League.objects.filter(is_active=True).select_related('country', 'sport')
        sport = self.request.query_params.get('sport')
        country = self.request.query_params.get('country')
        if sport:
            qs = qs.filter(sport__slug=sport)
        if country:
            qs = qs.filter(country__code__iexact=country)
        return qs.order_by('priority', 'name')


class CompetitionListView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = CompetitionSerializer
    pagination_class = None

    def get_queryset(self):
        qs = Competition.objects.filter(is_active=True).select_related(
            'league__country', 'league__sport', 'sport',
        )
        sport = self.request.query_params.get('sport')
        country = self.request.query_params.get('country')
        league = self.request.query_params.get('league')
        if sport:
            qs = qs.filter(sport__slug=sport)
        if country:
            qs = qs.filter(league__country__code__iexact=country)
        if league:
            qs = qs.filter(league__slug=league)
        return qs


class MatchListView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = MatchListSerializer

    def get_queryset(self):
        qs = Match.objects.select_related(
            'home_team', 'away_team',
            'competition__sport',
            'competition__league__country',
        ).prefetch_related('markets__selections')
        competition = self.request.query_params.get('competition')
        sport = self.request.query_params.get('sport')
        country = self.request.query_params.get('country')
        league = self.request.query_params.get('league')
        day = self.request.query_params.get('day')
        match_status = self.request.query_params.get('status')

        if competition:
            qs = qs.filter(competition__slug=competition)
        if sport:
            qs = qs.filter(competition__sport__slug=sport)
        if country:
            qs = qs.filter(competition__league__country__code__iexact=country)
        if league:
            qs = qs.filter(competition__league__slug=league)
        if match_status:
            qs = qs.filter(status=match_status)

        if day == 'today':
            qs = qs.filter(kickoff_at__date=timezone.now().date())
        elif day == 'tomorrow':
            qs = qs.filter(kickoff_at__date=(timezone.now() + timedelta(days=1)).date())
        elif day == 'live':
            return qs.filter(status='live')

        return qs.filter(status__in=['scheduled', 'live'])


class MatchDetailView(generics.RetrieveAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = MatchDetailSerializer
    queryset = Match.objects.prefetch_related('markets__selections').select_related(
        'competition__sport', 'competition__league__country',
        'home_team', 'away_team',
    )
    lookup_field = 'id'


class MatchMarketsView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = MarketSerializer
    pagination_class = None

    def get_queryset(self):
        return Market.objects.filter(
            match_id=self.kwargs['id']
        ).prefetch_related('selections').order_by('market_type')


class OddsHistoryView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = OddsHistorySerializer

    def get_queryset(self):
        return OddsHistory.objects.filter(selection_id=self.kwargs['selection_id'])[:50]


# ─── /api/v1/odds/ ───────────────────────────────────────────────────────────

class OddsView(generics.ListAPIView):
    """Matches with full odds, filterable by sport / country / league / competition."""
    permission_classes = [permissions.AllowAny]
    serializer_class = MatchDetailSerializer

    def get_queryset(self):
        qs = Match.objects.filter(
            status__in=['scheduled', 'live'],
        ).select_related(
            'home_team', 'away_team',
            'competition__sport',
            'competition__league__country',
        ).prefetch_related('markets__selections')

        sport = self.request.query_params.get('sport')
        country = self.request.query_params.get('country')
        league = self.request.query_params.get('league')
        competition = self.request.query_params.get('competition')
        day = self.request.query_params.get('day')
        match_status = self.request.query_params.get('status')

        if sport:
            qs = qs.filter(competition__sport__slug=sport)
        if country:
            qs = qs.filter(competition__league__country__code__iexact=country)
        if league:
            qs = qs.filter(competition__league__slug=league)
        if competition:
            qs = qs.filter(competition__slug=competition)
        if match_status:
            qs = qs.filter(status=match_status)
        if day == 'today':
            qs = qs.filter(kickoff_at__date=timezone.now().date())
        elif day == 'tomorrow':
            qs = qs.filter(kickoff_at__date=(timezone.now() + timedelta(days=1)).date())
        elif day == 'live':
            qs = qs.filter(status='live')
        return qs.order_by('kickoff_at')


class MixedOddsView(APIView):
    """Featured selections drawn from multiple sports and leagues."""
    permission_classes = [permissions.AllowAny]

    # Primary market type per sport
    _PRIMARY = {
        'basketball': 'moneyline',
        'tennis': 'match_winner',
        'hockey': '1x2',
    }

    def get(self, request):
        sport_filter = request.query_params.get('sport')
        count = min(int(request.query_params.get('count', 12)), 30)

        qs = Match.objects.filter(
            status__in=['scheduled', 'live'],
        ).select_related(
            'home_team', 'away_team',
            'competition__sport',
            'competition__league__country',
        ).prefetch_related('markets__selections').order_by('kickoff_at')

        if sport_filter:
            qs = qs.filter(competition__sport__slug=sport_filter)

        seen_leagues = set()
        mixed = []

        for match in qs[:150]:
            league_key = (
                match.competition.league_id or match.competition_id,
                match.competition.sport_id,
            )
            if league_key in seen_leagues:
                continue

            sport_slug = (
                match.competition.sport.slug
                if match.competition.sport_id else 'football'
            )
            primary_type = self._PRIMARY.get(sport_slug, '1x2')

            market = (
                match.markets.filter(market_type=primary_type, status='open').first()
                or match.markets.filter(status='open').first()
            )
            if not market:
                continue
            if not market.selections.filter(is_suspended=False).exists():
                continue

            data = MatchListSerializer(match).data
            data['featured_market'] = MarketSerializer(market).data
            mixed.append(data)
            seen_leagues.add(league_key)

            if len(mixed) >= count:
                break

        return Response(mixed)
