from django.urls import path
from . import views

urlpatterns = [
    path('sports/', views.SportListView.as_view(), name='sports'),
    path('countries/', views.CountryListView.as_view(), name='countries'),
    path('leagues/', views.LeagueListView.as_view(), name='leagues'),
    path('competitions/', views.CompetitionListView.as_view(), name='competitions'),
    path('matches/', views.MatchListView.as_view(), name='matches'),
    path('matches/<uuid:id>/', views.MatchDetailView.as_view(), name='match_detail'),
    path('matches/<uuid:id>/markets/', views.MatchMarketsView.as_view(), name='match_markets'),
    path('selections/<uuid:selection_id>/odds-history/', views.OddsHistoryView.as_view(), name='odds_history'),
]
