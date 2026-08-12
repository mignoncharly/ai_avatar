from app.config import settings


CELERY_BEAT_SCHEDULE = {
    "billing-reconcile-subscription-status": {
        "task": "app.workers.billing_tasks.reconcile_subscription_status",
        "schedule": 3600.0,
    },
    "jobs-reconcile-stuck-jobs": {
        "task": "app.workers.maintenance_tasks.reconcile_stuck_jobs",
        "schedule": 300.0,
        "kwargs": {"older_than_minutes": settings.stuck_job_after_minutes},
    },
    "videos-reconcile-provider-status": {
        "task": "app.workers.maintenance_tasks.reconcile_provider_videos",
        "schedule": 300.0,
    },
    "storage-cleanup-orphaned-uploads": {
        "task": "app.workers.maintenance_tasks.cleanup_orphaned_uploads",
        "schedule": 3600.0,
    },
}
