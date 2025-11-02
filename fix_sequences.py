"""
Quick script to fix PostgreSQL sequence issues after data ingestion.
Run this script if you get "duplicate key" errors when registering new customers.
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'credit_system.settings')
django.setup()

from django.db import connection

def fix_sequences():
    with connection.cursor() as cursor:
        print("Fixing customer_id sequence...")
        cursor.execute("""
            SELECT setval(pg_get_serial_sequence('customers', 'customer_id'),
                          COALESCE((SELECT MAX(customer_id) FROM customers), 1));
        """)

        print("Fixing loan_id sequence...")
        cursor.execute("""
            SELECT setval(pg_get_serial_sequence('loans', 'loan_id'),
                          COALESCE((SELECT MAX(loan_id) FROM loans), 1));
        """)

    print("✅ Sequences fixed successfully!")

if __name__ == '__main__':
    fix_sequences()
