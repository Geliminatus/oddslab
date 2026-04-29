from django.urls import path
from . import views

urlpatterns = [
    path('', views.OddsView.as_view(), name='odds'),
    path('mixed/', views.MixedOddsView.as_view(), name='odds-mixed'),
]
