from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenBlacklistView
from . import views

urlpatterns = [
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', TokenObtainPairView.as_view(), name='login'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('logout/', TokenBlacklistView.as_view(), name='logout'),
    path('me/', views.MeView.as_view(), name='me'),
    path('me/verify-otp/', views.VerifyOtpView.as_view(), name='verify_otp'),
    path('me/kyc/', views.KycCaseListView.as_view(), name='kyc_list'),
    path('me/kyc/initiate/', views.InitiateKycView.as_view(), name='kyc_initiate'),
]
