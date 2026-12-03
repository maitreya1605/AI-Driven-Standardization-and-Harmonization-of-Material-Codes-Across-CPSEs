from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from ai_engine.preprocessing import preprocess_description
from ai_engine.specification_extractor import compare_specifications, extract_specifications
from audit.models import AuditLog
from materials.services import create_material_record
from organizations.models import Organization
from .models import DuplicateCandidate

User = get_user_model()


class DeduplicationAndAIEngineTests(APITestCase):
    def setUp(self):
        self.org_a = Organization.objects.create(name='CPSE A', organization_code='CPSE_A')
        self.org_b = Organization.objects.create(name='CPSE B', organization_code='CPSE_B')
        self.org_c = Organization.objects.create(name='CPSE C', organization_code='CPSE_C')
        self.reviewer = User.objects.create_user(
            username='rev1', password='Password123!', role=User.Role.REVIEWER
        )
        self.mat_a = create_material_record(
            validated_data={
                'organization': self.org_a,
                'original_material_code': 'MAT001',
                'original_description': 'Stainless Steel Hex Bolt Grade 304 M10x50',
                'category': 'Fasteners',
            },
            user=self.reviewer,
        )
        self.mat_b = create_material_record(
            validated_data={
                'organization': self.org_b,
                'original_material_code': 'BOLT102',
                'original_description': 'SS HEX BOLT Grade 304 10 MM X 50 MM',
                'category': 'Fasteners',
            },
            user=self.reviewer,
        )
        self.mat_c_conflict = create_material_record(
            validated_data={
                'organization': self.org_c,
                'original_material_code': 'ST010',
                'original_description': 'Stainless Steel Hex Bolt Grade 316 M10x50',
                'category': 'Fasteners',
            },
            user=self.reviewer,
        )

    def test_preprocessing_and_spec_conflict_detection(self):
        norm = preprocess_description('SS HEX BOLT 10 MM X 50 MM')
        self.assertIn('stainless steel', norm)
        self.assertIn('hexagonal', norm)

        spec_304 = extract_specifications('SS304 Bolt M10x50')
        spec_316 = extract_specifications('SS316 Bolt M10x50')
        sim, mismatches = compare_specifications(spec_304, spec_316)
        self.assertTrue(len(mismatches) > 0)
        self.assertIn('grade', mismatches[0].lower())
        self.assertLess(sim, 0.7)

    def test_deduplication_run_and_approval_workflow(self):
        self.client.force_authenticate(user=self.reviewer)
        run_res = self.client.post('/api/v1/deduplication/run/', {'cross_org_only': True}, format='json')
        self.assertEqual(run_res.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(run_res.data['new_candidates_created'], 1)

        # Ensure conflicting SS304 vs SS316 pair is flagged with mismatch_reasons and NOT HIGH tier
        conflict_pair = DuplicateCandidate.objects.filter(
            material_a__in=[self.mat_a, self.mat_c_conflict],
            material_b__in=[self.mat_a, self.mat_c_conflict],
        ).first()
        if conflict_pair:
            self.assertTrue(len(conflict_pair.mismatch_reasons) > 0)
            self.assertNotEqual(conflict_pair.confidence_tier, 'HIGH')

        # Approve matching pair (MAT001 vs BOLT102)
        matching_pair = DuplicateCandidate.objects.filter(
            material_a__in=[self.mat_a, self.mat_b],
            material_b__in=[self.mat_a, self.mat_b],
        ).first()
        self.assertIsNotNone(matching_pair)
        app_res = self.client.post(f'/api/v1/deduplication/candidates/{matching_pair.id}/approve/')
        self.assertEqual(app_res.status_code, status.HTTP_200_OK)
        self.assertEqual(app_res.data['match_status'], 'APPROVED')
        self.assertTrue(AuditLog.objects.filter(action='DUPLICATE_APPROVED').exists())
