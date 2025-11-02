from django.core.management.base import BaseCommand
from loans.models import Customer, Loan
from django.db import transaction
import pandas as pd
from pathlib import Path
from decimal import Decimal
from datetime import datetime


class Command(BaseCommand):
    help = 'Ingest customer and loan data from Excel files'

    def handle(self, *args, **options):
        base_dir = Path(__file__).resolve().parent.parent.parent.parent

        # Paths to Excel files
        customer_file = base_dir / 'customer_data.xlsx'
        loan_file = base_dir / 'loan_data.xlsx'

        if not customer_file.exists():
            self.stdout.write(self.style.ERROR(f'Customer file not found: {customer_file}'))
            return

        if not loan_file.exists():
            self.stdout.write(self.style.ERROR(f'Loan file not found: {loan_file}'))
            return

        self.stdout.write(self.style.SUCCESS('Starting data ingestion...'))

        # Read Excel files
        self.stdout.write('Reading customer data...')
        customer_df = pd.read_excel(customer_file)

        self.stdout.write('Reading loan data...')
        loan_df = pd.read_excel(loan_file)

        # Ingest customers
        self.ingest_customers(customer_df)

        # Ingest loans
        self.ingest_loans(loan_df)

        # Update current_debt for all customers
        self.update_customer_debt()

        self.stdout.write(self.style.SUCCESS('Data ingestion completed successfully!'))

    @transaction.atomic
    def ingest_customers(self, df):
        """Ingest customer data from DataFrame."""
        self.stdout.write('Ingesting customers...')

        # Standardize column names (handle potential variations)
        df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')

        customers_created = 0
        customers_updated = 0

        for _, row in df.iterrows():
            customer_id = int(row['customer_id'])

            # Prepare customer data
            customer_data = {
                'first_name': str(row['first_name']).strip(),
                'last_name': str(row['last_name']).strip(),
                'age': int(row.get('age', 18)),
                'phone_number': int(row['phone_number']),
                'monthly_salary': Decimal(str(row['monthly_salary'])),
                'approved_limit': Decimal(str(row['approved_limit'])),
                'current_debt': Decimal(str(row.get('current_debt', 0))),
            }

            # Check if customer exists
            customer, created = Customer.objects.update_or_create(
                customer_id=customer_id,
                defaults=customer_data
            )

            if created:
                customers_created += 1
            else:
                customers_updated += 1

        self.stdout.write(self.style.SUCCESS(
            f'Customers: {customers_created} created, {customers_updated} updated'
        ))

    @transaction.atomic
    def ingest_loans(self, df):
        """Ingest loan data from DataFrame."""
        self.stdout.write('Ingesting loans...')

        # Standardize column names
        df.columns = df.columns.str.strip().str.lower().str.replace(' ', '_')

        loans_created = 0
        loans_updated = 0
        errors = 0

        for _, row in df.iterrows():
            try:
                customer_id = int(row['customer_id'])
                loan_id = int(row['loan_id'])

                # Get customer
                try:
                    customer = Customer.objects.get(customer_id=customer_id)
                except Customer.DoesNotExist:
                    self.stdout.write(self.style.WARNING(
                        f'Customer {customer_id} not found for loan {loan_id}'
                    ))
                    errors += 1
                    continue

                # Parse dates
                start_date = self.parse_date(row['start_date'])
                end_date = self.parse_date(row['end_date'])

                # Prepare loan data
                loan_data = {
                    'customer': customer,
                    'loan_amount': Decimal(str(row['loan_amount'])),
                    'tenure': int(row['tenure']),
                    'interest_rate': Decimal(str(row['interest_rate'])),
                    'monthly_repayment': Decimal(str(row['monthly_repayment'])),
                    'emis_paid_on_time': int(row['emis_paid_on_time']),
                    'start_date': start_date,
                    'end_date': end_date,
                }

                # Create or update loan
                loan, created = Loan.objects.update_or_create(
                    loan_id=loan_id,
                    defaults=loan_data
                )

                if created:
                    loans_created += 1
                else:
                    loans_updated += 1

            except Exception as e:
                self.stdout.write(self.style.ERROR(
                    f'Error processing loan {row.get("loan_id", "unknown")}: {str(e)}'
                ))
                errors += 1

        self.stdout.write(self.style.SUCCESS(
            f'Loans: {loans_created} created, {loans_updated} updated, {errors} errors'
        ))

    def parse_date(self, date_value):
        """Parse date from various formats."""
        if pd.isna(date_value):
            return None

        if isinstance(date_value, datetime):
            return date_value.date()

        if isinstance(date_value, str):
            # Try common date formats
            for fmt in ['%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%d-%m-%Y']:
                try:
                    return datetime.strptime(date_value, fmt).date()
                except ValueError:
                    continue

        return None

    @transaction.atomic
    def update_customer_debt(self):
        """Update current_debt for all customers based on active loans."""
        from django.utils import timezone
        from django.db.models import Sum

        self.stdout.write('Updating customer debt...')

        today = timezone.now().date()
        customers = Customer.objects.all()
        updated_count = 0

        for customer in customers:
            # Get all active loans (loans that haven't ended yet)
            active_loans = Loan.objects.filter(
                customer=customer,
                end_date__gte=today
            )

            # Sum up the loan amounts
            total_debt = active_loans.aggregate(
                total=Sum('loan_amount')
            )['total'] or Decimal('0')

            customer.current_debt = total_debt
            customer.save()
            updated_count += 1

        self.stdout.write(self.style.SUCCESS(
            f'Updated debt for {updated_count} customers'
        ))
