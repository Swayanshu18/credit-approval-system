from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = 'Reset PostgreSQL sequences for auto-increment fields'

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            # Reset sequence for customers table
            cursor.execute("""
                SELECT setval(pg_get_serial_sequence('customers', 'customer_id'),
                              (SELECT MAX(customer_id) FROM customers) + 1);
            """)

            # Reset sequence for loans table
            cursor.execute("""
                SELECT setval(pg_get_serial_sequence('loans', 'loan_id'),
                              (SELECT MAX(loan_id) FROM loans) + 1);
            """)

        self.stdout.write(self.style.SUCCESS('Successfully reset sequences'))
