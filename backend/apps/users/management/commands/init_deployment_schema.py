"""Create the private PostgreSQL schema before applying Django migrations."""
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = 'Create the configured PostgreSQL schema; does not migrate or delete tables'

    def handle(self, *args, **options):
        if connection.vendor != 'postgresql':
            raise CommandError('This command requires PostgreSQL')
        schema = getattr(settings, 'DJANGO_DB_SCHEMA', 'public')
        if schema == 'public':
            raise CommandError('Set DJANGO_DB_SCHEMA to a dedicated schema, e.g. jobseek')
        with connection.cursor() as cursor:
            cursor.execute(f'CREATE SCHEMA IF NOT EXISTS {connection.ops.quote_name(schema)}')
        self.stdout.write(self.style.SUCCESS('Deployment schema is ready; run migrate next'))
