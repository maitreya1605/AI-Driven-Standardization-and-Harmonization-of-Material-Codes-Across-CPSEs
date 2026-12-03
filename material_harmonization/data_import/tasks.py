from celery import shared_task
from .models import ImportJob
from .services import process_import_job


@shared_task
def run_import_job_task(job_id: int) -> int:
    job = ImportJob.objects.get(id=job_id)
    process_import_job(job)
    return job.id

