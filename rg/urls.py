from django.urls import path
from . import views

urlpatterns = [
    path('deposit-limits/', views.DepositLimitView.as_view(), name='deposit_limits'),
    path('self-exclusion/', views.SelfExclusionView.as_view(), name='self_exclusion'),
]
