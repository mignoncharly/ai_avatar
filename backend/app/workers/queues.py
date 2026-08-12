from dataclasses import dataclass


DEFAULT_QUEUE = "default"
AVATAR_QUEUE = "avatar"
VOICE_QUEUE = "voice"
VIDEO_QUEUE = "video"
BILLING_QUEUE = "billing"
MAINTENANCE_QUEUE = "maintenance"


@dataclass(frozen=True)
class QueueDefinition:
    name: str
    worker_name: str
    purpose: str


QUEUE_DEFINITIONS = [
    QueueDefinition(DEFAULT_QUEUE, "worker-default", "dataset validation and general tasks"),
    QueueDefinition(AVATAR_QUEUE, "worker-avatar", "avatar orchestration"),
    QueueDefinition(VOICE_QUEUE, "worker-voice", "voice provider calls"),
    QueueDefinition(VIDEO_QUEUE, "worker-video", "video provider calls and long renders"),
    QueueDefinition(BILLING_QUEUE, "worker-billing", "billing and Stripe work"),
    QueueDefinition(MAINTENANCE_QUEUE, "worker-maintenance", "reconciliation and cleanup"),
]
