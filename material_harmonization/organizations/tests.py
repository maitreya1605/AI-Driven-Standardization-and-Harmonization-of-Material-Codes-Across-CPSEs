from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase
from .models import Organization

User = get_user_model()


class OrganizationPermissionTests(APITestCase):
    def setUp(self):
        self.org_a = Organization.objects.create(name='Org A', organization_code='ORG_A')
        self.org_b = Organization.objects.create(name='Org B', organization_code='ORG_B')
        self.officer_a = User.objects.create_user(
            username='off_a', password='Password123!', organization=self.org_a, role=User.Role.OFFICER
        )
        self.superadmin = User.objects.create_superuser(
            username='sadmin', password='Password123!', email='sa@cpse.in', role=User.Role.SUPERADMIN
        )

    def test_officer_sees_only_own_org_and_cannot_create_org(self):
        self.client.force_authenticate(user=self.officer_a)
        list_res = self.client.get('/api/v1/organizations/')
        self.assertEqual(list_res.status_code, status.HTTP_200_OK)
        codes = [o['organization_code'] for o in list_res.data['results']]
        self.assertEqual(codes, ['ORG_A'])

        create_res = self.client.post(
            '/api/v1/organizations/',
            {'name': 'Org C', 'organization_code': 'ORG_C'},
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_403_FORBIDDEN)

    def test_superadmin_can_create_and_list_all_orgs(self):
        self.client.force_authenticate(user=self.superadmin)
        create_res = self.client.post(
            '/api/v1/organizations/',
            {'name': 'Org C', 'organization_code': 'ORG_C'},
            format='json',
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        list_res = self.client.get('/api/v1/organizations/')
        self.assertEqual(list_res.data['count'], 3)
