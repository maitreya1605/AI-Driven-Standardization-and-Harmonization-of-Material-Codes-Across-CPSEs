from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsReviewerOrAbove
from materials.models import Material
from .models import StandardMaterial
from .serializers import GenerateStandardSerializer, StandardMaterialSerializer
from .services import approve_standard_material, generate_standard_proposal


class StandardizationGenerateView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = GenerateStandardSerializer

    def post(self, request):
        serializer = GenerateStandardSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        material = get_object_or_404(Material, id=serializer.validated_data['material_id'])
        if not request.user.is_superadmin and not request.user.is_reviewer_or_above:
            if request.user.organization_id != material.organization_id:
                return Response(
                    {'detail': 'Not authorized for this organization material.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        result = generate_standard_proposal(
            material=material,
            user=request.user,
            category_override=serializer.validated_data.get('category', ''),
        )
        data = StandardMaterialSerializer(result['standard_material']).data
        data['missing_critical_attributes'] = result['missing_critical_attributes']
        return Response(data, status=status.HTTP_201_CREATED)


class StandardizationPendingListView(generics.ListAPIView):
    queryset = StandardMaterial.objects.filter(
        status__in=[StandardMaterial.Status.DRAFT, StandardMaterial.Status.PENDING_APPROVAL]
    )
    serializer_class = StandardMaterialSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['category', 'status']
    search_fields = ['common_material_code', 'standardized_description']


class StandardizationApproveView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsReviewerOrAbove]
    serializer_class = StandardMaterialSerializer

    def post(self, request, pk):
        std_mat = get_object_or_404(StandardMaterial, pk=pk)
        updated = approve_standard_material(
            std_material=std_mat,
            reviewer=request.user,
            status_choice=StandardMaterial.Status.APPROVED,
        )
        return Response(StandardMaterialSerializer(updated).data, status=status.HTTP_200_OK)
