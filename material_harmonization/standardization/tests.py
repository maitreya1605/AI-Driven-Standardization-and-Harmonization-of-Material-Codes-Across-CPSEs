from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from materials.services import create_material_record
from organizations.models import Organization

User = get_user_model()


class StandardizationTests(APITestCase):
    def setUp(self):
        self.org = Organization.objects.create(name='CPSE A', organization_code='CPSE_A')
        self.reviewer = User.objects.create_user(
            username='std_rev', password='Password123!', organization=self.org, role=User.Role.REVIEWER
        )
        self.mat = create_material_record(
            validated_data={
                'organization': self.org,
                'original_material_code': 'MAT001',
                'original_description': 'SS HEX BOLT M10 X 50 MM',
                'category': 'Fasteners',
            },
            user=self.reviewer,
        )

    def test_standardization_generate_and_approve(self):
        self.client.force_authenticate(user=self.reviewer)
        gen_res = self.client.post(
            '/api/v1/standardization/generate/',
            {'material_id': self.mat.id, 'category': 'Fasteners'},
            format='json',
        )
        self.assertEqual(gen_res.status_code, status.HTTP_201_CREATED)
        self.assertTrue(gen_res.data['common_material_code'].startswith('NAT-FAS-'))
        self.assertIn('Stainless Steel', gen_res.data['standardized_description'])

        std_id = gen_res.data['id']
        app_res = self.client.post(f'/api/v1/standardization/{std_id}/approve/')
        self.assertEqual(app_res.status_code, status.HTTP_200_OK)
        self.assertEqual(app_res.data['status'], 'APPROVED')
