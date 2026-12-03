from rest_framework import generics, permissions
from accounts.permissions import IsReviewerOrAbove
from .models import AuditLog
from .serializers import AuditLogSerializer


class AuditLogListView(generics.ListAPIView):
    queryset = AuditLog.objects.select_related('user').all()
    serializer_class = AuditLogSerializer
    permission_classes = [permissions.IsAuthenticated, IsReviewerOrAbove]
    filterset_fields = ['action', 'entity_type', 'entity_id', 'user']
    search_fields = ['action', 'entity_type', 'entity_id']
    ordering_fields = ['timestamp']
