from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)

urlpatterns = [
    path('admin/', admin.site.urls),
    # OpenAPI / Swagger Documentation
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
    # Versioned REST API v1
    path('api/v1/auth/', include('accounts.urls')),
    path('api/v1/organizations/', include('organizations.urls')),
    path('api/v1/materials/', include('materials.urls')),
    path('api/v1/import/', include('data_import.urls')),
    path('api/v1/deduplication/', include('deduplication.urls')),
    path('api/v1/standardization/', include('standardization.urls')),
    path('api/v1/harmonization/', include('harmonization.urls')),
    path('api/v1/analytics/', include('analytics.urls')),
    path('api/v1/audit/', include('audit.urls')),
    # Django Default Template Engine Frontend (MVT)
    path('', include('config.web_urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
