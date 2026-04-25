from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/auth/', include('accounts.urls')),
    path('api/v1/wallet/', include('wallet.urls')),
    path('api/v1/sports/', include('sports.urls')),
    path('api/v1/tickets/', include('betting.urls')),
    path('api/v1/rg/', include('rg.urls')),
    path('api/v1/notifications/', include('notifications.urls')),
    # Serve the SPA for everything else
    path('', TemplateView.as_view(template_name='index.html'), name='home'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
