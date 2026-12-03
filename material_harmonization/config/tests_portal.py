from django.contrib.auth import get_user_model
from django.test import TestCase

User = get_user_model()


class PortalTemplateTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser(
            username='portal_admin',
            email='portal@cpse.in',
            password='Password123!',
            role=User.Role.SUPERADMIN,
        )

    def test_portal_pages_render_with_200(self):
        login_page = self.client.get('/login/')
        self.assertEqual(login_page.status_code, 200)

        self.client.force_login(self.user)
        for path in ['/', '/materials/', '/duplicates/', '/standardization/', '/import/', '/audit/']:
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200, f'Failed on {path}')

