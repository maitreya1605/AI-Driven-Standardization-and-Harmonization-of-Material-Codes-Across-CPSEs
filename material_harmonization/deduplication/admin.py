from django.contrib import admin
from .models import DuplicateCandidate


@admin.register(DuplicateCandidate)
class DuplicateCandidateAdmin(admin.ModelAdmin):
    list_display = ('id', 'material_a', 'material_b', 'overall_score', 'confidence_tier', 'match_status')
    list_filter = ('match_status', 'confidence_tier')
