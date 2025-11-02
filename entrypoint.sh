#!/bin/bash

# Wait for PostgreSQL to be ready
echo "Waiting for PostgreSQL..."
while ! nc -z db 5432; do
  sleep 0.1
done
echo "PostgreSQL started"

# Run migrations
echo "Running migrations..."
python manage.py makemigrations --noinput
python manage.py migrate --noinput

# Collect static files
echo "Collecting static files..."
python manage.py collectstatic --noinput || true

# Create superuser if it doesn't exist
echo "from django.contrib.auth import get_user_model; User = get_user_model(); User.objects.filter(username='admin').exists() or User.objects.create_superuser('admin', 'admin@example.com', 'admin')" | python manage.py shell || true

# Ingest data
echo "Ingesting data from Excel files..."
python manage.py ingest_data || echo "Data ingestion failed or already completed"

# Reset sequences after data ingestion
echo "Resetting database sequences..."
python manage.py reset_sequences || true

# Start server
echo "Starting server..."
exec "$@"
