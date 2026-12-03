from rest_framework import serializers
from materials.serializers import MaterialSerializer
from .models import DuplicateCandidate


class DuplicateCandidateSerializer(serializers.ModelSerializer):
    material_a_detail = MaterialSerializer(source='material_a', read_only=True)
    material_b_detail = MaterialSerializer(source='material_b', read_only=True)
    reviewed_by_username = serializers.CharField(
        source='reviewed_by.username', read_only=True, default=None
    )

    class Meta:
        model = DuplicateCandidate
        fields = [
            'id',
            'material_a',
            'material_b',
            'material_a_detail',
            'material_b_detail',
            'semantic_similarity',
            'specification_similarity',
            'category_similarity',
            'overall_score',
            'confidence_tier',
            'match_status',
            'mismatch_reasons',
            'reviewed_by',
            'reviewed_by_username',
            'reviewed_at',
            'created_at',
        ]


class DuplicateRunSerializer(serializers.Serializer):
    cross_org_only = serializers.BooleanField(default=True)


class DuplicateRejectSerializer(serializers.Serializer):
    reason = serializers.CharField(required=False, allow_blank=True, default='')

