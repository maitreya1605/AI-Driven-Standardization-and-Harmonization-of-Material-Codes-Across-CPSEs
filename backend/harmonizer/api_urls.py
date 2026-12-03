from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import (
    CPSEViewSet, MaterialCategoryViewSet,
    HarmonizedStandardCodeViewSet, CPSEMaterialMasterViewSet,
    HarmonizationAuditLogViewSet, AnalyticsAPIView, ClusterDiscoveryAPIView
)

router = DefaultRouter()
router.register(r'cpses', CPSEViewSet, basename='api-cpse')
router.register(r'categories', MaterialCategoryViewSet, basename='api-category')
router.register(r'standard-codes', HarmonizedStandardCodeViewSet, basename='api-standard-code')
router.register(r'materials', CPSEMaterialMasterViewSet, basename='api-material')
router.register(r'audit-logs', HarmonizationAuditLogViewSet, basename='api-audit-log')

urlpatterns = [
    path('', include(router.urls)),
    path('analytics/summary/', AnalyticsAPIView.as_view(), name='api-analytics-summary'),
    path('clustering/discover/', ClusterDiscoveryAPIView.as_view(), name='api-clustering-discover'),
]

