from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase
from organizations.models import Organization
from .models import Material

User = get_user_model()


class MaterialCRUDTests(APITestCase):
    def setUp(self):
        self.org_a = Organization.objects.create(name='CPSE A', organization_code='CPSE_A')
        self.org_b = Organization.objects.create(name='CPSE B', organization_code='CPSE_B')
        self.user_a = User.objects.create_user(
            username='user_a', password='Password123!', organization=self.org_a, role=User.Role.OFFICER
        )
        self.mat_b = Material.objects.create(
            organization=self.org_b,
            original_material_code='B-001',
            original_description='SS HEX BOLT 10 MM X 50 MM',
        )

    def test_material_crud_and_org_isolation(self):
        self.client.force_authenticate(user=self.user_a)
        create_res = self.client.post(
            '/api/v1/materials/',
            {
                'organization': self.org_a.id,
                'original_material_code': 'MAT001',
                'original_description': 'Stainless Steel Hex Bolt M10x50',
                'category': 'Fasteners',
                'unit_of_measurement': 'NOS',
            },
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_res.data['unit_of_measurement'], 'EA')
        self.assertIn('dimension', create_res.data['technical_specifications'])

        # User A cannot read Org B's material
        other_res = self.client.get(f'/api/v1/materials/{self.mat_b.id}/')
        self.assertEqual(other_res.status_code, status.HTTP_404_NOT_FOUND)

        # Update & delete own material
        mat_id = create_res.data['id']
        upd_res = self.client.patch(
            f'/api/v1/materials/{mat_id}/',
            {'category': 'Industrial Fasteners'},
            format='json',
        )
        self.assertEqual(upd_res.status_code, status.HTTP_200_OK)
        del_res = self.client.delete(f'/api/v1/materials/{mat_id}/')
        self.assertEqual(del_res.status_code, status.HTTP_204_NO_CONTENT)
