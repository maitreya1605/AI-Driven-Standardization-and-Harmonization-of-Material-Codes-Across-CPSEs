from django.db import models


class Material(models.Model):
    """Original material record belonging to a specific CPSE organization."""

    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.CASCADE,
        related_name='materials',
    )
    original_material_code = models.CharField(max_length=100, db_index=True)
    original_description = models.TextField()
    normalized_description = models.TextField(blank=True, default='', db_index=True)
    category = models.CharField(max_length=120, blank=True, default='', db_index=True)
    subcategory = models.CharField(max_length=120, blank=True, default='')
    manufacturer = models.CharField(max_length=150, blank=True, default='')
    technical_specifications = models.JSONField(default=dict, blank=True)
    unit_of_measurement = models.CharField(max_length=30, blank=True, default='EA')
    source_file = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['organization', 'original_material_code'],
                name='unique_material_code_per_organization',
            )
        ]
        indexes = [
            models.Index(fields=['organization', 'category']),
            models.Index(fields=['original_material_code']),
        ]

    def __str__(self):
        return f"[{self.organization.organization_code}] {self.original_material_code}: {self.original_description[:50]}"
