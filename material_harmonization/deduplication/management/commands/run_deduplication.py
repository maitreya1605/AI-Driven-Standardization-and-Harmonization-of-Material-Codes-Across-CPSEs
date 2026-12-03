from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from organizations.models import Organization
from standardization.models import NamingTemplate
from deduplication.services import run_deduplication_pipeline

User = get_user_model()


class Command(BaseCommand):
    help = 'Runs background AI deduplication pipeline across all materials.'

    def add_arguments(self, parser):
        parser.add_argument('--cross-org-only', action='store_true', default=True)

    def handle(self, *args, **options):
        admin_user = User.objects.filter(is_superuser=True).first()
        res = run_deduplication_pipeline(
            user=admin_user,
            cross_org_only=options['cross_org_only'],
        )
        self.stdout.write(self.style.SUCCESS(f"Deduplication complete: {res}"))

