from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from organizations.models import Organization

User = get_user_model()


class AuthenticationTests(APITestCase):
    def setUp(self):
        self.org = Organization.objects.create(
            name='CPSE Alpha', organization_code='CPSE_A', organization_type='MAHARATNA'
        )

    def test_register_login_and_profile(self):
        reg_res = self.client.post(
            reverse('auth-register'),
            {
                'username': 'officer1',
                'email': 'officer1@cpse.in',
                'password': 'StrongPassword123!',
                'organization': self.org.id,
                'role': 'OFFICER',
            },
            format='json',
        )
        self.assertEqual(reg_res.status_code, status.HTTP_201_CREATED)

        login_res = self.client.post(
            reverse('auth-login'),
            {'username': 'officer1', 'password': 'StrongPassword123!'},
            format='json',
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        self.assertIn('access', login_res.data)
        self.assertIn('refresh', login_res.data)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_res.data['access']}")
        prof_res = self.client.get(reverse('auth-profile'))
        self.assertEqual(prof_res.status_code, status.HTTP_200_OK)
        self.assertEqual(prof_res.data['organization_code'], 'CPSE_A')

    def test_prevent_self_register_superadmin(self):
        res = self.client.post(
            reverse('auth-register'),
            {
                'username': 'hacker',
                'email': 'hacker@cpse.in',
                'password': 'StrongPassword123!',
                'role': 'SUPERADMIN',
            },
            format='json',
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
