from rest_framework import permissions, viewsets
from accounts.permissions import IsSameOrganizationOrSuperAdmin
from .models import Material
from .serializers import MaterialSerializer
from .services import create_material_record, delete_material_record, update_material_record


class MaterialViewSet(viewsets.ModelViewSet):
    serializer_class = MaterialSerializer
    permission_classes = [permissions.IsAuthenticated, IsSameOrganizationOrSuperAdmin]
    filterset_fields = ['organization', 'category', 'subcategory', 'unit_of_measurement']
    search_fields = ['original_material_code', 'original_description', 'normalized_description', 'manufacturer']
    ordering_fields = ['created_at', 'original_material_code']

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Material.objects.none()
        user = self.request.user
        qs = Material.objects.select_related('organization').all()
        if user.is_superadmin or user.role == 'REVIEWER':
            return qs
        if user.organization_id:
            return qs.filter(organization_id=user.organization_id)
        return qs.none()

    def perform_create(self, serializer):
        org = serializer.validated_data.get('organization') or self.request.user.organization
        validated = {**serializer.validated_data, 'organization': org}
        serializer.instance = create_material_record(validated_data=validated, user=self.request.user)

    def perform_update(self, serializer):
        serializer.instance = update_material_record(
            instance=serializer.instance,
            validated_data=serializer.validated_data,
            user=self.request.user,
        )

    def perform_destroy(self, instance):
        delete_material_record(instance=instance, user=self.request.user)
