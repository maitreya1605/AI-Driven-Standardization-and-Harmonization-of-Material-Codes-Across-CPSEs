from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsReviewerOrAbove
from .models import DuplicateCandidate
from .serializers import (
    DuplicateCandidateSerializer,
    DuplicateRejectSerializer,
    DuplicateRunSerializer,
)
from .services import (
    approve_duplicate_candidate,
    reject_duplicate_candidate,
    run_deduplication_pipeline,
)


class DeduplicationRunView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsReviewerOrAbove]
    serializer_class = DuplicateRunSerializer

    def post(self, request):
        serializer = DuplicateRunSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        result = run_deduplication_pipeline(
            user=request.user,
            cross_org_only=serializer.validated_data.get('cross_org_only', True),
        )
        return Response(result, status=status.HTTP_200_OK)


class DuplicateCandidateListView(generics.ListAPIView):
    queryset = DuplicateCandidate.objects.select_related(
        'material_a', 'material_a__organization',
        'material_b', 'material_b__organization',
        'reviewed_by',
    ).all()
    serializer_class = DuplicateCandidateSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['match_status', 'confidence_tier']
    ordering_fields = ['overall_score', 'created_at']


class DuplicateCandidateDetailView(generics.RetrieveAPIView):
    queryset = DuplicateCandidate.objects.select_related(
        'material_a', 'material_a__organization',
        'material_b', 'material_b__organization',
        'reviewed_by',
    ).all()
    serializer_class = DuplicateCandidateSerializer
    permission_classes = [permissions.IsAuthenticated]


class DuplicateCandidateApproveView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsReviewerOrAbove]
    serializer_class = DuplicateCandidateSerializer

    def post(self, request, pk):
        candidate = get_object_or_404(DuplicateCandidate, pk=pk)
        updated = approve_duplicate_candidate(candidate=candidate, reviewer=request.user)
        return Response(DuplicateCandidateSerializer(updated).data, status=status.HTTP_200_OK)


class DuplicateCandidateRejectView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsReviewerOrAbove]
    serializer_class = DuplicateRejectSerializer

    def post(self, request, pk):
        candidate = get_object_or_404(DuplicateCandidate, pk=pk)
        serializer = DuplicateRejectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = reject_duplicate_candidate(
            candidate=candidate,
            reviewer=request.user,
            reason=serializer.validated_data.get('reason', ''),
        )
        return Response(DuplicateCandidateSerializer(updated).data, status=status.HTTP_200_OK)
