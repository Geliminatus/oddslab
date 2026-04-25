from django.urls import path
from . import views

urlpatterns = [
    path('', views.NotificationListView.as_view(), name='notifications'),
    path('<uuid:id>/read/', views.MarkReadView.as_view(), name='notification_read'),
]
