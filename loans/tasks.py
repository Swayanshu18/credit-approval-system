from celery import shared_task
from django.core.management import call_command
import logging

logger = logging.getLogger(__name__)


@shared_task
def ingest_data_async():
    """Celery task to ingest data from Excel files asynchronously."""
    try:
        logger.info("Starting data ingestion task...")
        call_command('ingest_data')
        logger.info("Data ingestion completed successfully")
        return "Data ingestion completed"
    except Exception as e:
        logger.error(f"Data ingestion failed: {str(e)}")
        raise
