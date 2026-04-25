from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Competition, Match, Market, Selection, OddsHistory
from .serializers import (
    CompetitionSerializer, MatchListSerializer, MatchDetailSerializer,
    MarketSerializer, OddsHistorySerializer,
)


class CompetitionListView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = CompetitionSerializer
    queryset = Competition.objects.filter(is_active=True)


class MatchListView(generics.ListAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = MatchListSerializer

    def get_queryset(self):
        qs = Match.objects.select_related('home_team', 'away_team', 'competition')
        competition = self.request.query_params.get('competition')
        status = self.request.query_params.get('status')
        day = self.request.query_params.get('day')  # 'today' | 'tomorrow' | 'live'
        if competition:
            qs = qs.filter(competition__slug=competition)
        if status:
            qs = qs.filter(status=status)
        if day == 'today':
            now = timezone.now()
            qs = qs.filter(kickoff_at__date=now.date())
        elif day == 'tomorrow':
            from datetime import timedelta
            tomorrow = (timezone.now() + timedelta(days=1)).date()
            qs = qs.filter(kickoff_at__date=tomorrow)
        elif day == 'live':
            qs = qs.filter(status='live')
        return qs.filter(status__in=['scheduled', 'live'])


class MatchDetailView(generics.RetrieveAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = MatchDetailSerializer
    queryset = Match.objects.prefetch_related('markets__selections')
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
