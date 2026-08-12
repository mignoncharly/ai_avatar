from app.core.celery_app import celery_app


@celery_app.task(name="app.workers.tasks.debug_ping")
def debug_ping() -> str:
    return "pong"
