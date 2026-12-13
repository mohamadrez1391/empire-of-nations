"""URL configuration for Empire of Nations."""
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/auth/', include('accounts.urls')),
    path('api/v1/', include('game.urls')),
    path('api/v1/admin/', include('game.admin_urls')),
    path('api/healthz/', lambda r: __import__('django.http', fromlist=['JsonResponse']).JsonResponse({'ok': True, 'version': '3.0.0'})),
    path('api/', lambda r: __import__('django.http', fromlist=['JsonResponse']).JsonResponse({
        'name': 'Empire of Nations API',
        'version': '3.0.0',
        'endpoints': {
            'auth': '/api/v1/auth/',
            'worlds': '/api/v1/worlds/',
            'countries': '/api/v1/countries/',
            'offers': '/api/v1/offers/',
            'alliances': '/api/v1/alliances/',
            'admin': '/api/v1/admin/',
        }
    })),
]
