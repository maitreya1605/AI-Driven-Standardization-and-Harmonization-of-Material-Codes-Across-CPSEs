from drf_spectacular.utils import extend_schema
from rest_framework import permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from .services import (
    get_category_analytics,
    get_duplicate_analytics,
    get_organization_analytics,
    get_overview_analytics,
)


class AnalyticsOverviewView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses={200: dict})
    def get(self, request):
        return Response(get_overview_analytics())


class AnalyticsOrganizationsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses={200: list})
    def get(self, request):
        return Response(get_organization_analytics())


class AnalyticsCategoriesView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses={200: list})
    def get(self, request):
        return Response(get_category_analytics())


class AnalyticsDuplicatesView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(responses={200: dict})
    def get(self, request):
        return Response(get_duplicate_analytics())
