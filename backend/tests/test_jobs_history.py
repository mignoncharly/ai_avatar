from unittest.mock import Mock
import uuid
from datetime import datetime, timedelta, timezone

from app.db.session import get_db
from app.repositories.avatar_repository import AvatarRepository
from app.repositories.dataset_repository import DatasetRepository
from app.repositories.job_repository import JobRepository
from app.repositories.usage_repository import UsageRepository
from app.services.reconciliation_service import ReconciliationService


def signup(client, email: str, password: str = "Str0ngPass!23") -> tuple[str, str]:
    response = client.post("/api/v1/auth/signup", json={"email": email, "password": password})
    assert response.status_code == 201
    payload = response.json()
    return payload["access_token"], payload["user"]["id"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_jobs_list_and_get_are_user_scoped(client) -> None:
    owner_token, owner_id = signup(client, "owner@example.com")
    other_token, _ = signup(client, "other@example.com")
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        job = JobRepository(session).create(
            user_id=uuid.UUID(owner_id),
            job_type="dataset_validation",
            resource_type="dataset",
            payload={"example": "value"},
        )
        job_id = str(job.id)
    finally:
        db_generator.close()

    list_response = client.get("/api/v1/jobs", headers=auth_headers(owner_token))
    get_response = client.get(f"/api/v1/jobs/{job_id}", headers=auth_headers(owner_token))
    other_response = client.get(f"/api/v1/jobs/{job_id}", headers=auth_headers(other_token))

    assert list_response.status_code == 200
    assert len(list_response.json()) == 1
    assert get_response.status_code == 200
    assert other_response.status_code == 403


def test_retry_failed_dataset_job_requeues_validation(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        dataset = DatasetRepository(session).create(
            dataset_id=uuid.uuid4(),
            user_id=uuid.UUID(user_id),
            video_storage_key="video.mp4",
            audio_storage_key="audio.wav",
            bucket="test-bucket",
        )
        job = JobRepository(session).create(
            user_id=uuid.UUID(user_id),
            job_type="dataset_validation",
            resource_type="dataset",
            resource_id=dataset.id,
        )
        JobRepository(session).mark_failed(job, "failed")
        dataset_id = str(dataset.id)
        job_id = str(job.id)
    finally:
        db_generator.close()

    delay_mock = Mock()
    monkeypatch.setattr("app.api.routes.jobs.validate_dataset_task.delay", delay_mock)

    response = client.post(f"/api/v1/jobs/{job_id}/retry", headers=auth_headers(token))

    assert response.status_code == 200
    assert response.json()["status"] == "queued"
    delay_mock.assert_called_once_with(dataset_id, job_id)


def test_stuck_avatar_job_reconciliation_marks_resource_failed(client) -> None:
    _, user_id = signup(client, "owner@example.com")
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        dataset = DatasetRepository(session).create(
            dataset_id=uuid.uuid4(),
            user_id=uuid.UUID(user_id),
            video_storage_key="video.mp4",
            audio_storage_key="audio.wav",
            bucket="test-bucket",
        )
        avatar = AvatarRepository(session).create(uuid.UUID(user_id), dataset.id, "Founder Clone")
        job = JobRepository(session).create(
            user_id=uuid.UUID(user_id),
            job_type="avatar",
            resource_type="avatar",
            resource_id=avatar.id,
        )
        job.status = "running"
        job.updated_at = datetime.now(timezone.utc) - timedelta(minutes=120)
        session.add(job)
        session.commit()

        reconciled = ReconciliationService(session).reconcile_stuck_jobs(older_than_minutes=60)
        session.refresh(avatar)
        session.refresh(job)

        assert [item.id for item in reconciled] == [job.id]
        assert job.status == "failed"
        assert avatar.status == "failed"
        assert avatar.failure_reason == "Avatar job was reconciled as stuck."
    finally:
        db_generator.close()


def test_history_usage_is_user_scoped(client) -> None:
    token, user_id = signup(client, "owner@example.com")
    other_token, other_id = signup(client, "other@example.com")
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        UsageRepository(session).create(
            user_id=uuid.UUID(user_id),
            action="generate_video",
            credits_used=5,
        )
        UsageRepository(session).create(
            user_id=uuid.UUID(other_id),
            action="generate_video",
            credits_used=7,
        )
    finally:
        db_generator.close()

    response = client.get("/api/v1/history/usage", headers=auth_headers(token))
    other_response = client.get("/api/v1/history/usage", headers=auth_headers(other_token))

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["credits_used"] == 5
    assert other_response.status_code == 200
    assert len(other_response.json()) == 1
    assert other_response.json()[0]["credits_used"] == 7
