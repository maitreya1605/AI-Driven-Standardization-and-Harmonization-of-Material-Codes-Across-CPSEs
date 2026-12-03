from django.conf import settings
from django.db import models


class ImportJob(models.Model):
    """Tracks CSV/Excel material catalog import jobs."""

    class FileType(models.TextChoices):
        CSV = 'CSV', 'CSV'
        XLSX = 'XLSX', 'Excel (XLSX)'
        XLS = 'XLS', 'Excel (XLS)'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        PROCESSING = 'PROCESSING', 'Processing'
        COMPLETED = 'COMPLETED', 'Completed'
        FAILED = 'FAILED', 'Failed'

    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.CASCADE,
        related_name='import_jobs',
    )
    uploaded_file = models.FileField(upload_to='imports/%Y/%m/%d/')
    file_type = models.CharField(max_length=10, choices=FileType.choices)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True
    )
    column_mapping = models.JSONField(default=dict, blank=True)
    total_rows = models.PositiveIntegerField(default=0)
    successful_rows = models.PositiveIntegerField(default=0)
    failed_rows = models.PositiveIntegerField(default=0)
    error_report = models.JSONField(default=list, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='import_jobs',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['organization', 'status']),
        ]

    def __str__(self):
        return f"ImportJob #{self.id} ({self.organization.organization_code}) - {self.status}"
