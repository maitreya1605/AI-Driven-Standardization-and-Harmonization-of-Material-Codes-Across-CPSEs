import csv
import os
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from organizations.models import Organization
from .models import ImportJob
from .serializers import FileUploadSerializer, ImportJobSerializer
from .services import process_import_job


class ImportUploadView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    serializer_class = FileUploadSerializer

    def post(self, request):
        serializer = FileUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        uploaded_file = serializer.validated_data['file']
        column_mapping = serializer.validated_data.get('column_mapping', {})
        org_id = serializer.validated_data.get('organization')

        if org_id:
            if not request.user.is_superadmin and request.user.organization_id != org_id:
                return Response(
                    {'detail': 'You cannot upload data for another organization.'},
                    status=status.HTTP_403_FORBIDDEN,
                )
            org = get_object_or_404(Organization, id=org_id)
        elif request.user.organization:
            org = request.user.organization
        else:
            return Response(
                {'detail': 'organization is required.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ext = os.path.splitext(uploaded_file.name)[1].lower()
        file_type = (
            ImportJob.FileType.CSV
            if ext == '.csv'
            else ImportJob.FileType.XLSX
            if ext == '.xlsx'
            else ImportJob.FileType.XLS
        )

        job = ImportJob.objects.create(
            organization=org,
            uploaded_file=uploaded_file,
            file_type=file_type,
            column_mapping=column_mapping,
            created_by=request.user,
        )
        process_import_job(job)

        return Response(ImportJobSerializer(job).data, status=status.HTTP_201_CREATED)


class ImportJobListView(generics.ListAPIView):
    serializer_class = ImportJobSerializer
    permission_classes = [permissions.IsAuthenticated]
    filterset_fields = ['organization', 'status', 'file_type']

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return ImportJob.objects.none()
        user = self.request.user
        qs = ImportJob.objects.select_related('organization').all()
        if user.is_superadmin or user.role == 'REVIEWER':
            return qs
        if user.organization_id:
            return qs.filter(organization_id=user.organization_id)
        return qs.none()


class ImportJobDetailView(generics.RetrieveAPIView):
    serializer_class = ImportJobSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return ImportJob.objects.none()
        user = self.request.user
        qs = ImportJob.objects.select_related('organization').all()
        if user.is_superadmin or user.role == 'REVIEWER':
            return qs
        if user.organization_id:
            return qs.filter(organization_id=user.organization_id)
        return qs.none()


class ImportJobErrorsView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = ImportJobSerializer

    def get(self, request, pk):
        job = get_object_or_404(ImportJob, pk=pk)
        if not request.user.is_superadmin and request.user.role != 'REVIEWER':
            if request.user.organization_id != job.organization_id:
                return Response(
                    {'detail': 'Not authorized to view this import job.'},
                    status=status.HTTP_403_FORBIDDEN,
                )

        if request.query_params.get('format') == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="import_job_{job.id}_errors.csv"'
            writer = csv.DictWriter(response, fieldnames=['row', 'code', 'error'])
            writer.writeheader()
            for err in job.error_report:
                writer.writerow(err)
            return response

        return Response({
            'job_id': job.id,
            'status': job.status,
            'total_rows': job.total_rows,
            'successful_rows': job.successful_rows,
            'failed_rows': job.failed_rows,
            'errors': job.error_report,
        })
