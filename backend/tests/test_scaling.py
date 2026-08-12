import uuid
from datetime import datetime, timedelta, timezone

import pytest

from app.config import settings
from app.core.celery_app import celery_app
from app.db.session import get_db
from app.models.job import Job
from app.repositories.job_repository import JobRepository
from app.services.provider_rate_limit_service import ProviderRateLimitService, reset_provider_rate_limits
from app.services.reconciliation_service import ReconciliationService
from app.workers.queues import AVATAR_QUEUE, BILLING_QUEUE, DEFAULT_QUEUE, MAINTENANCE_QUEUE, VIDEO_QUEUE


def signup(client, email: str, password: str = "Str0ngPass!23") -> tuple[str, str]:
    response = client.post("/api/v1/auth/signup", json={"email": email, "password": password})
    assert response.status_code == 201
    payload = response.json()
    return payload["access_token"], payload["user"]["id"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_queue_routing_is_separated_by_work_type() -> None:
    routes = celery_app.conf.task_routes

    assert routes["app.workers.dataset_tasks.validate_dataset_task"]["queue"] == DEFAULT_QUEUE
    assert routes["app.workers.avatar_tasks.create_avatar_pipeline"]["queue"] == AVATAR_QUEUE
    assert routes["app.workers.video_tasks.generate_video_pipeline"]["queue"] == VIDEO_QUEUE
    assert routes["app.workers.billing_tasks.process_stripe_event"]["queue"] == BILLING_QUEUE
    assert routes["app.workers.maintenance_tasks.reconcile_stuck_jobs"]["queue"] == MAINTENANCE_QUEUE


def test_job_events_endpoint_returns_timeline(client) -> None:
    token, user_id = signup(client, "owner@example.com")
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        job = JobRepository(session).create(
            user_id=uuid.UUID(user_id),
            job_type="video",
            resource_type="video",
            payload={"video_id": "example"},
        )
        JobRepository(session).update_progress(job, "generating video")
        job_id = str(job.id)
    finally:
        db_generator.close()

    response = client.get(f"/api/v1/jobs/{job_id}/events", headers=auth_headers(token))

    assert response.status_code == 200
    assert [event["event_type"] for event in response.json()] == ["queued", "progress"]


def test_job_acquire_is_idempotent(client) -> None:
    _, user_id = signup(client, "owner@example.com")
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        repository = JobRepository(session)
        job = repository.create(user_id=uuid.UUID(user_id), job_type="video")

        first_acquire = repository.acquire_for_execution(job, "starting")
        second_acquire = repository.acquire_for_execution(job, "starting")

        assert first_acquire is True
        assert second_acquire is False
        assert session.get(Job, job.id).status == "running"
    finally:
        db_generator.close()


def test_reconciliation_marks_stuck_jobs_failed(client) -> None:
    _, user_id = signup(client, "owner@example.com")
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        repository = JobRepository(session)
        job = repository.create(user_id=uuid.UUID(user_id), job_type="video")
        repository.mark_running(job, "generating video")
        job.updated_at = datetime.now(timezone.utc) - timedelta(hours=2)
        session.add(job)
        session.commit()

        reconciled = ReconciliationService(session).reconcile_stuck_jobs(older_than_minutes=60)

        assert len(reconciled) == 1
        assert session.get(Job, job.id).status == "failed"
    finally:
        db_generator.close()


def test_provider_rate_limit_falls_back_and_limits_in_memory(monkeypatch) -> None:
    reset_provider_rate_limits()
    monkeypatch.setattr(settings, "openai_rate_limit_per_minute", 1)
    monkeypatch.setattr(
        "app.services.provider_rate_limit_service.get_redis_client",
        lambda: (_ for _ in ()).throw(ConnectionError("redis down")),
    )

    ProviderRateLimitService().acquire("openai")
    with pytest.raises(Exception) as exc_info:
        ProviderRateLimitService().acquire("openai")

    assert getattr(exc_info.value, "code", "") == "PROVIDER_RATE_LIMIT_EXCEEDED"


def test_internal_endpoints_require_token(client, monkeypatch) -> None:
    monkeypatch.setattr(settings, "internal_api_token", "internal-secret")
    monkeypatch.setattr(settings, "internal_allowed_cidrs", "")
    monkeypatch.setattr(
        "app.api.routes.internal.get_redis_client",
        lambda: type("FakeRedis", (), {"llen": lambda self, queue: 0})(),
    )

    forbidden = client.get("/api/v1/internal/queues")
    allowed = client.get("/api/v1/internal/queues", headers={"X-Internal-Token": "internal-secret"})
    provider_health = client.get("/api/v1/internal/provider-health", headers={"X-Internal-Token": "internal-secret"})
    startup_checks = client.get("/api/v1/internal/startup-checks", headers={"X-Internal-Token": "internal-secret"})

    assert forbidden.status_code == 403
    assert allowed.status_code == 200
    assert len(allowed.json()["queues"]) >= 5
    assert provider_health.status_code == 200
    assert "openai" in provider_health.json()
    assert startup_checks.status_code in {200, 503}
    assert "message" in startup_checks.json()["checks"][0]


def test_internal_endpoints_enforce_network_allowlist(client, monkeypatch) -> None:
    monkeypatch.setattr(settings, "internal_api_token", "internal-secret")
    monkeypatch.setattr(settings, "internal_allowed_cidrs", "127.0.0.1/32")

    response = client.get("/api/v1/internal/queues", headers={"X-Internal-Token": "internal-secret"})

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "INTERNAL_NETWORK_FORBIDDEN"
