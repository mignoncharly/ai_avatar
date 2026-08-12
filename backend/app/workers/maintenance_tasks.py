from app.core.celery_app import celery_app
from app.db.session import SessionLocal
from app.services.reconciliation_service import ReconciliationService


@celery_app.task(name="app.workers.maintenance_tasks.reconcile_stuck_jobs")
def reconcile_stuck_jobs(older_than_minutes: int = 60) -> int:
    with SessionLocal() as db:
        return len(ReconciliationService(db).reconcile_stuck_jobs(older_than_minutes))


@celery_app.task(name="app.workers.maintenance_tasks.reconcile_provider_videos")
def reconcile_provider_videos() -> int:
    with SessionLocal() as db:
        return ReconciliationService(db).reconcile_provider_videos()


@celery_app.task(name="app.workers.maintenance_tasks.cleanup_orphaned_uploads")
def cleanup_orphaned_uploads() -> int:
    with SessionLocal() as db:
        return ReconciliationService(db).cleanup_orphaned_uploads()
