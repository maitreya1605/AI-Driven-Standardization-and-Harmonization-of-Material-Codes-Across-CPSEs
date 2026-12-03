from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from organizations.models import Organization
from standardization.models import NamingTemplate

User = get_user_model()


class Command(BaseCommand):
    help = 'Seeds initial CPSE organizations, naming templates, and default superadmin/reviewer accounts.'

    def handle(self, *args, **options):
        orgs = [
            ('CPSE_A', 'Bharat Energy & Drilling Corp', 'MAHARATNA'),
            ('CPSE_B', 'National Power & Grid Corp', 'MAHARATNA'),
            ('CPSE_C', 'Hindustan Heavy Engineering Ltd', 'NAVRATNA'),
        ]
        for code, name, otype in orgs:
            Organization.objects.get_or_create(
                organization_code=code,
                defaults={'name': name, 'organization_type': otype},
            )

        templates = [
            ('Fasteners', '{material_type}, {grade}, {dimension}, {standard_identifier}', ['material_type', 'dimension']),
            ('Valves', '{material_type}, {diameter}, {pressure_rating}, {standard_identifier}', ['diameter', 'pressure_rating']),
            ('Pumps', '{material_type}, {power_rating}, {voltage}', ['power_rating', 'voltage']),
        ]
        for cat, pat, req in templates:
            NamingTemplate.objects.get_or_create(
                category=cat,
                defaults={'template_pattern': pat, 'required_attributes': req},
            )

        if not User.objects.filter(username='superadmin').exists():
            User.objects.create_superuser(
                username='superadmin',
                email='superadmin@cpse.gov.in',
                password='AdminPassword123!',
                role=User.Role.SUPERADMIN,
            )

        self.stdout.write(self.style.SUCCESS('Seeded CPSE organizations, naming templates, and superadmin.'))

