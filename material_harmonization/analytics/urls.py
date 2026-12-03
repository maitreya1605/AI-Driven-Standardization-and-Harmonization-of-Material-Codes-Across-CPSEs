from django.urls import path
from .views import (
    AnalyticsCategoriesView,
    AnalyticsDuplicatesView,
    AnalyticsOrganizationsView,
    AnalyticsOverviewView,
)

urlpatterns = [
    path('overview/', AnalyticsOverviewView.as_view(), name='analytics-overview'),
    path('organizations/', AnalyticsOrganizationsView.as_view(), name='analytics-organizations'),
    path('categories/', AnalyticsCategoriesView.as_view(), name='analytics-categories'),
    path('duplicates/', AnalyticsDuplicatesView.as_view(), name='analytics-duplicates'),
]

