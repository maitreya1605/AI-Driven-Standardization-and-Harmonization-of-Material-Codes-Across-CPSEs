from django.db import models


class NamingTemplate(models.Model):
    """Admin-configurable naming template per material category."""

    category = models.CharField(max_length=120, unique=True, db_index=True)
    template_pattern = models.CharField(
        max_length=255,
        help_text="e.g. '{material_type} {modifier} {noun}, {grade}, {dimension}'",
    )
    required_attributes = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['category']

    def __str__(self):
        return f"{self.category}: {self.template_pattern}"


class StandardMaterial(models.Model):
    """Canonical national standardized material identity."""

    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        PENDING_APPROVAL = 'PENDING_APPROVAL', 'Pending Approval'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    common_material_code = models.CharField(max_length=50, unique=True, db_index=True)
    standardized_description = models.TextField()
    category = models.CharField(max_length=120, blank=True, default='', db_index=True)
    subcategory = models.CharField(max_length=120, blank=True, default='')
    material_attributes = models.JSONField(default=dict, blank=True)
    unit_of_measurement = models.CharField(max_length=30, default='EA')
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING_APPROVAL,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['common_material_code']
        indexes = [
            models.Index(fields=['status', 'category']),
        ]

    def __str__(self):
        return f"{self.common_material_code} - {self.standardized_description[:60]}"
