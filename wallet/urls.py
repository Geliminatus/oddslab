from django.urls import path
from . import views

urlpatterns = [
    path('balance/', views.BalanceView.as_view(), name='wallet_balance'),
    path('deposit/', views.DepositView.as_view(), name='wallet_deposit'),
    path('withdraw/', views.WithdrawView.as_view(), name='wallet_withdraw'),
    path('transactions/', views.TransactionHistoryView.as_view(), name='wallet_transactions'),
]
