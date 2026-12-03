from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from audit.models import AuditLog
from materials.services import create_material_record
from organizations.models import Organization
from standardization.models import StandardMaterial

User = get_user_model()


class HarmonizationAndAnalyticsTests(APITestCase):
    def setUp(self):
        self.org_a = Organization.objects.create(name='CPSE A', organization_code='CPSE_A')
        self.org_b = Organization.objects.create(name='CPSE B', organization_code='CPSE_B')
        self.reviewer = User.objects.create_user(
            username='harm_rev', password='Password123!', role=User.Role.REVIEWER
        )
        self.mat_a = create_material_record(
            validated_data={
                'organization': self.org_a,
                'original_material_code': 'MAT001',
                'original_description': 'Stainless Steel Hex Bolt M10x50',
                'category': 'Fasteners',
            },
            user=self.reviewer,
        )
        self.mat_b = create_material_record(
            validated_data={
                'organization': self.org_b,
                'original_material_code': 'BOLT102',
                'original_description': 'SS HEX BOLT 10 MM X 50 MM',
                'category': 'Fasteners',
            },
            user=self.reviewer,
        )
        self.std = StandardMaterial.objects.create(
            common_material_code='NAT-FAS-0001',
            standardized_description='Stainless Steel Hexagonal Bolt, M10 x 50 mm',
            category='Fasteners',
            status=StandardMaterial.Status.APPROVED,
        )

    def test_harmonization_mapping_and_analytics(self):
        self.client.force_authenticate(user=self.reviewer)
        res = self.client.post(
            '/api/v1/harmonization/create/',
            {
                'material_ids': [self.mat_a.id, self.mat_b.id],
                'standard_material_id': self.std.id,
                'confidence_score': 0.95,
                'approve_immediately': True,
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(res.data), 2)
        self.assertTrue(AuditLog.objects.filter(action='MATERIAL_MAPPED').exists())

        ov_res = self.client.get('/api/v1/analytics/overview/')
        self.assertEqual(ov_res.status_code, status.HTTP_200_OK)
        self.assertEqual(ov_res.data['total_uploaded_materials'], 2)
        self.assertEqual(ov_res.data['harmonized_material_count'], 2)
        self.assertEqual(ov_res.data['harmonization_percentage'], 100.0)

        org_res = self.client.get('/api/v1/analytics/organizations/')
        self.assertEqual(org_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(org_res.data), 2)

        cat_res = self.client.get('/api/v1/analytics/categories/')
        self.assertEqual(cat_res.status_code, status.HTTP_200_OK)

        dup_res = self.client.get('/api/v1/analytics/duplicates/')
        self.assertEqual(dup_res.status_code, status.HTTP_200_OK)
