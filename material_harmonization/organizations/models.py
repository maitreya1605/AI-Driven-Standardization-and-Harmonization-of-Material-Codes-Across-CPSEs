from django.db import models


class Organization(models.Model):
    """Represents a Central Public Sector Enterprise (CPSE) or national authority."""

    ORG_TYPE_CHOICES = [
        ('MAHARATNA', 'Maharatna CPSE'),
        ('NAVRATNA', 'Navratna CPSE'),
        ('MINIRATNA', 'Miniratna CPSE'),
        ('CENTRAL_PSU', 'Central PSU / Authority'),
        ('REGULATOR', 'Regulatory / Coordinating Body'),
    ]

    name = models.CharField(max_length=255)
    organization_code = models.CharField(max_length=30, unique=True, db_index=True)
    organization_type = models.CharField(
        max_length=30, choices=ORG_TYPE_CHOICES, default='CENTRAL_PSU'
    )
    description = models.TextField(blank=True, default='')
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['organization_code']
        indexes = [
            models.Index(fields=['organization_code', 'is_active']),
        ]

    def __str__(self):
        return f"{self.organization_code} - {self.name}"
