from rest_framework import permissions, viewsets
from accounts.permissions import IsSuperAdmin
from audit.services import log_audit_event
from .models import Organization
from .serializers import OrganizationSerializer


class OrganizationViewSet(viewsets.ModelViewSet):
    queryset = Organization.objects.all()
    serializer_class = OrganizationSerializer
    filterset_fields = ['organization_type', 'is_active']
    search_fields = ['name', 'organization_code']
    ordering_fields = ['organization_code', 'created_at']

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAuthenticated(), IsSuperAdmin()]
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Organization.objects.none()
        user = self.request.user
        if user.is_superadmin:
            return Organization.objects.all()
        if user.organization_id:
            return Organization.objects.filter(id=user.organization_id)
        return Organization.objects.none()

    def perform_create(self, serializer):
        org = serializer.save()
        log_audit_event(
            user=self.request.user,
            action='ORGANIZATION_CREATED',
            entity_type='Organization',
            entity_id=org.id,
            new_values={'organization_code': org.organization_code, 'name': org.name},
        )
