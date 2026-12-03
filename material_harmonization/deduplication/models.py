from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class DuplicateCandidate(models.Model):
    """Represents a potential duplicate pair between two CPSE materials."""

    class MatchStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending Review'
        APPROVED = 'APPROVED', 'Approved Duplicate'
        REJECTED = 'REJECTED', 'Rejected / Not Duplicate'

    material_a = models.ForeignKey(
        'materials.Material',
        on_delete=models.CASCADE,
        related_name='duplicate_candidates_as_a',
    )
    material_b = models.ForeignKey(
        'materials.Material',
        on_delete=models.CASCADE,
        related_name='duplicate_candidates_as_b',
    )
    semantic_similarity = models.FloatField(default=0.0)
    specification_similarity = models.FloatField(default=0.0)
    category_similarity = models.FloatField(default=0.0)
    overall_score = models.FloatField(default=0.0, db_index=True)
    match_status = models.CharField(
        max_length=20,
        choices=MatchStatus.choices,
        default=MatchStatus.PENDING,
        db_index=True,
    )
    mismatch_reasons = models.JSONField(default=list, blank=True)
    confidence_tier = models.CharField(max_length=20, default='MEDIUM')
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_duplicates',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-overall_score', '-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['material_a', 'material_b'],
                name='unique_duplicate_candidate_pair',
            )
        ]
        indexes = [
            models.Index(fields=['match_status', 'overall_score']),
        ]

    def clean(self):
        if self.material_a_id and self.material_b_id:
            if self.material_a_id == self.material_b_id:
                raise ValidationError('A material cannot be compared with itself.')
            if self.material_a_id > self.material_b_id:
                # Canonical ordering so (A, B) and (B, A) are never stored twice
                self.material_a_id, self.material_b_id = self.material_b_id, self.material_a_id

    def save(self, *args, **kwargs):
        if self.material_a_id and self.material_b_id and self.material_a_id > self.material_b_id:
            self.material_a_id, self.material_b_id = self.material_b_id, self.material_a_id
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Pair({self.material_a_id}, {self.material_b_id}) score={self.overall_score:.2f} [{self.match_status}]"
