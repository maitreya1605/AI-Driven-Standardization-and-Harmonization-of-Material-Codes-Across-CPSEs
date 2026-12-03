from django.conf import settings
from django.db import models
from django.db.models import Q


class MaterialMapping(models.Model):
    """Maps an original CPSE Material to a common StandardMaterial."""

    class ApprovalStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    class MatchingMethod(models.TextChoices):
        AI_PIPELINE = 'AI_PIPELINE', 'AI Matching Pipeline'
        DEDUP_MERGE = 'DEDUP_MERGE', 'Duplicate Approval Merge'
        MANUAL = 'MANUAL', 'Manual Mapping'

    material = models.ForeignKey(
        'materials.Material',
        on_delete=models.CASCADE,
        related_name='mappings',
    )
    standard_material = models.ForeignKey(
        'standardization.StandardMaterial',
        on_delete=models.CASCADE,
        related_name='material_mappings',
    )
    confidence_score = models.FloatField(default=0.0)
    matching_method = models.CharField(
        max_length=30, choices=MatchingMethod.choices, default=MatchingMethod.AI_PIPELINE
    )
    approval_status = models.CharField(
        max_length=20,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.PENDING,
        db_index=True,
    )
    is_active = models.BooleanField(default=True, db_index=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_mappings',
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['material'],
                condition=Q(is_active=True),
                name='unique_active_mapping_per_material',
            )
        ]
        indexes = [
            models.Index(fields=['approval_status', 'is_active']),
        ]

    def __str__(self):
        return f"{self.material.original_material_code} -> {self.standard_material.common_material_code} ({self.approval_status})"
