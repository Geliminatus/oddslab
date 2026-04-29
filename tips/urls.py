from django.urls import path
from . import views

urlpatterns = [
    path('', views.TipListView.as_view(), name='tips-list'),
    path('<uuid:pk>/purchase/', views.PurchaseTipView.as_view(), name='tip-purchase'),
    path('my/', views.MyTipsView.as_view(), name='my-tips'),
    path('bundle/', views.MyBundleView.as_view(), name='tip-bundle'),
]
