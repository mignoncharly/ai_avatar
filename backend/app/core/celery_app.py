from celery import Celery
from kombu import Queue

from app.config import settings
from app.workers.queues import (
    AVATAR_QUEUE,
    BILLING_QUEUE,
    DEFAULT_QUEUE,
    MAINTENANCE_QUEUE,
    VIDEO_QUEUE,
    VOICE_QUEUE,
)
from app.workers.schedules import CELERY_BEAT_SCHEDULE

celery_app = Celery(
    "ai_avatar_pipeline",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.workers.tasks",
        "app.workers.dataset_tasks",
        "app.workers.avatar_tasks",
        "app.workers.video_tasks",
        "app.workers.billing_tasks",
        "app.workers.maintenance_tasks",
        "app.workers.webhook_tasks",
    ],
)

celery_app.conf.update(
    task_default_queue=DEFAULT_QUEUE,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    task_routes={
        "app.workers.tasks.debug_ping": {"queue": DEFAULT_QUEUE},
        "app.workers.dataset_tasks.validate_dataset_task": {"queue": DEFAULT_QUEUE},
        "app.workers.avatar_tasks.create_avatar_pipeline": {"queue": AVATAR_QUEUE},
        "app.workers.video_tasks.generate_video_pipeline": {"queue": VIDEO_QUEUE},
        "app.workers.billing_tasks.process_stripe_event": {"queue": BILLING_QUEUE},
        "app.workers.billing_tasks.apply_monthly_plan_credits": {"queue": BILLING_QUEUE},
        "app.workers.billing_tasks.reconcile_subscription_status": {"queue": BILLING_QUEUE},
        "app.workers.maintenance_tasks.reconcile_stuck_jobs": {"queue": MAINTENANCE_QUEUE},
        "app.workers.maintenance_tasks.reconcile_provider_videos": {"queue": MAINTENANCE_QUEUE},
        "app.workers.maintenance_tasks.cleanup_orphaned_uploads": {"queue": MAINTENANCE_QUEUE},
        "app.workers.webhook_tasks.dispatch_event": {"queue": "webhooks"},
        "app.workers.webhook_tasks.retry_failed_delivery": {"queue": "webhooks"},
    },
    task_queues=(
        Queue(DEFAULT_QUEUE, routing_key=DEFAULT_QUEUE),
        Queue(AVATAR_QUEUE, routing_key=AVATAR_QUEUE),
        Queue(VOICE_QUEUE, routing_key=VOICE_QUEUE),
        Queue(VIDEO_QUEUE, routing_key=VIDEO_QUEUE),
        Queue(BILLING_QUEUE, routing_key=BILLING_QUEUE),
        Queue(MAINTENANCE_QUEUE, routing_key=MAINTENANCE_QUEUE),
        Queue("webhooks", routing_key="webhooks"),
    ),
    beat_schedule=CELERY_BEAT_SCHEDULE,
)
