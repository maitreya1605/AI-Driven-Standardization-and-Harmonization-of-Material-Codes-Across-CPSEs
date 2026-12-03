from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model with organization scoping and RBAC roles."""

    class Role(models.TextChoices):
        SUPERADMIN = 'SUPERADMIN', 'Super Admin'
        ADMIN = 'ADMIN', 'Organization Admin'
        OFFICER = 'OFFICER', 'Procurement Officer'
        REVIEWER = 'REVIEWER', 'Material Reviewer'

    organization = models.ForeignKey(
        'organizations.Organization',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
    )
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.OFFICER,
        db_index=True,
    )
    phone = models.CharField(max_length=20, blank=True, default='')
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['username']
        indexes = [
            models.Index(fields=['role', 'is_active']),
        ]

    @property
    def is_superadmin(self) -> bool:
        return self.is_superuser or self.role == self.Role.SUPERADMIN

    @property
    def is_reviewer_or_above(self) -> bool:
        return self.is_superadmin or self.role in {self.Role.ADMIN, self.Role.REVIEWER}

    def __str__(self):
        org_code = self.organization.organization_code if self.organization else 'GLOBAL'
        return f"{self.username} ({self.role} @ {org_code})"
