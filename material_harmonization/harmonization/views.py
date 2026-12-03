from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsReviewerOrAbove
from standardization.models import StandardMaterial
from .models import MaterialMapping
from .serializers import HarmonizationCreateSerializer, MaterialMappingSerializer
from .services import create_harmonization_mappings


class HarmonizationMappingListView(generics.ListAPIView):
    serializer_class = MaterialMappingSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['approval_status', 'is_active', 'matching_method', 'standard_material']
    search_fields = [
        'material__original_material_code',
        'standard_material__common_material_code',
        'standard_material__standardized_description',
    ]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return MaterialMapping.objects.none()
        user = self.request.user
        qs = MaterialMapping.objects.select_related(
            'material', 'material__organization', 'standard_material'
        ).all()
        if user.is_superadmin or user.role == 'REVIEWER':
            return qs
        if user.organization_id:
            return qs.filter(material__organization_id=user.organization_id)
        return qs.none()


class HarmonizationCreateView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsReviewerOrAbove]
    serializer_class = HarmonizationCreateSerializer

    def post(self, request):
        serializer = HarmonizationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        std_mat = get_object_or_404(
            StandardMaterial, id=serializer.validated_data['standard_material_id']
        )

        try:
            mappings = create_harmonization_mappings(
                material_ids=serializer.validated_data['material_ids'],
                standard_material=std_mat,
                user=request.user,
                confidence_score=serializer.validated_data['confidence_score'],
                matching_method=serializer.validated_data['matching_method'],
                approve_immediately=serializer.validated_data['approve_immediately'],
                replace_existing=serializer.validated_data['replace_existing'],
            )
        except DjangoValidationError as exc:
            return Response({'detail': exc.messages}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            MaterialMappingSerializer(mappings, many=True).data,
            status=status.HTTP_201_CREATED,
        )


class HarmonizationDetailView(generics.RetrieveAPIView):
    serializer_class = MaterialMappingSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return MaterialMapping.objects.none()
        user = self.request.user
        qs = MaterialMapping.objects.select_related(
            'material', 'material__organization', 'standard_material'
        ).all()
        if user.is_superadmin or user.role == 'REVIEWER':
            return qs
        if user.organization_id:
            return qs.filter(material__organization_id=user.organization_id)
        return qs.none()
