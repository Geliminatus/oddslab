from django.urls import path
from . import views

urlpatterns = [
    path('', views.TicketListView.as_view(), name='ticket_list'),
    path('place/', views.PlaceBetView.as_view(), name='place_bet'),
    path('<uuid:id>/', views.TicketDetailView.as_view(), name='ticket_detail'),
    path('<uuid:id>/cashout/', views.CashoutView.as_view(), name='cashout'),
]
