from unittest.mock import ANY, Mock
import uuid
from datetime import datetime, timezone

from app.db.session import get_db
from app.models.user import User
from app.repositories.dataset_repository import DatasetRepository


def signup(client, email: str, password: str = "Str0ngPass!23") -> str:
    response = client.post("/api/v1/auth/signup", json={"email": email, "password": password})
    assert response.status_code == 201
    return response.json()["access_token"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def create_dataset(client, token: str) -> str:
    response = client.post(
        "/api/v1/datasets",
        headers=auth_headers(token),
        json={"video_filename": "dataset-video.mp4", "audio_filename": "dataset-audio.wav"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def mark_dataset_valid(client, dataset_id: str) -> None:
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        dataset = DatasetRepository(session).get_by_id(uuid.UUID(dataset_id))
        DatasetRepository(session).update_validation(dataset, "valid", {"passed": True, "checks": []})
    finally:
        db_generator.close()


def get_user_id(client, email: str) -> str:
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        user = session.query(User).filter(User.email == email).one()
        return str(user.id)
    finally:
        db_generator.close()


def set_entitlement(client, user_id: str, plan: str = "pro", status: str = "trialing") -> None:
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        user = session.get(User, uuid.UUID(user_id))
        user.plan = plan
        user.subscription_status = status
        user.email_verified_at = datetime.now(timezone.utc)
        session.add(user)
        session.commit()
    finally:
        db_generator.close()


def test_create_avatar_requires_valid_dataset(client) -> None:
    token = signup(client, "owner@example.com")
    dataset_id = create_dataset(client, token)

    response = client.post(
        "/api/v1/avatars",
        headers=auth_headers(token),
        json={"dataset_id": dataset_id, "name": "Founder Clone"},
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "DATASET_NOT_VALID"


def test_create_avatar_queues_pipeline_for_valid_dataset(client, monkeypatch) -> None:
    token = signup(client, "owner@example.com")
    dataset_id = create_dataset(client, token)
    mark_dataset_valid(client, dataset_id)
    user_id = get_user_id(client, "owner@example.com")
    set_entitlement(client, user_id)
    delay_mock = Mock()
    verify_mock = Mock()
    monkeypatch.setattr("app.api.routes.avatars.create_avatar_pipeline.delay", delay_mock)
    monkeypatch.setattr("app.api.routes.avatars.StorageService.verify_object_exists", verify_mock)

    response = client.post(
        "/api/v1/avatars",
        headers=auth_headers(token),
        json={
            "dataset_id": dataset_id,
            "name": "Founder Clone",
            "consent_video_storage_key": "user/00000000-0000-0000-0000-000000000000/avatar-consents/one/consent.mp4",
        },
    )

    assert response.status_code == 403

    response = client.post(
        "/api/v1/avatars",
        headers=auth_headers(token),
        json={
            "dataset_id": dataset_id,
            "name": "Founder Clone",
            "consent_video_storage_key": f"user/{user_id}/avatar-consents/one/consent.mp4",
        },
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["queued"] is True
    assert payload["avatar"]["status"] == "processing"
    assert payload["avatar"]["name"] == "Founder Clone"
    assert payload["avatar"]["consent_video_storage_key"].endswith("/consent.mp4")
    delay_mock.assert_called_once_with(payload["avatar"]["id"], None, ANY)
    verify_mock.assert_called_once_with(f"user/{user_id}/avatar-consents/one/consent.mp4")


def test_free_user_cannot_create_avatar_directly(client, monkeypatch) -> None:
    token = signup(client, "free@example.com")
    dataset_id = create_dataset(client, token)
    mark_dataset_valid(client, dataset_id)
    monkeypatch.setattr("app.api.routes.avatars.StorageService.verify_object_exists", Mock())
    user_id = get_user_id(client, "free@example.com")

    response = client.post(
        "/api/v1/avatars",
        headers=auth_headers(token),
        json={
            "dataset_id": dataset_id,
            "name": "Founder Clone",
            "consent_video_storage_key": f"user/{user_id}/avatar-consents/one/consent.mp4",
        },
    )

    assert response.status_code == 402
    assert response.json()["error"]["code"] == "SUBSCRIPTION_REQUIRED"


def test_canceled_user_cannot_create_avatar(client, monkeypatch) -> None:
    token = signup(client, "canceled@example.com")
    dataset_id = create_dataset(client, token)
    mark_dataset_valid(client, dataset_id)
    monkeypatch.setattr("app.api.routes.avatars.StorageService.verify_object_exists", Mock())
    user_id = get_user_id(client, "canceled@example.com")
    set_entitlement(client, user_id, plan="pro", status="canceled")

    response = client.post(
        "/api/v1/avatars",
        headers=auth_headers(token),
        json={
            "dataset_id": dataset_id,
            "name": "Founder Clone",
            "consent_video_storage_key": f"user/{user_id}/avatar-consents/one/consent.mp4",
        },
    )

    assert response.status_code == 402
    assert response.json()["error"]["code"] == "SUBSCRIPTION_REQUIRED"


def test_paid_unverified_user_cannot_create_avatar(client, monkeypatch) -> None:
    token = signup(client, "unverified@example.com")
    dataset_id = create_dataset(client, token)
    mark_dataset_valid(client, dataset_id)
    monkeypatch.setattr("app.api.routes.avatars.StorageService.verify_object_exists", Mock())
    user_id = get_user_id(client, "unverified@example.com")
    set_entitlement(client, user_id)

    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        user = session.get(User, uuid.UUID(user_id))
        user.email_verified_at = None
        session.add(user)
        session.commit()
    finally:
        db_generator.close()

    response = client.post(
        "/api/v1/avatars",
        headers=auth_headers(token),
        json={
            "dataset_id": dataset_id,
            "name": "Founder Clone",
            "consent_video_storage_key": f"user/{user_id}/avatar-consents/one/consent.mp4",
        },
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "EMAIL_VERIFICATION_REQUIRED"


def test_create_avatar_requires_consent_video_for_valid_dataset(client, monkeypatch) -> None:
    token = signup(client, "owner@example.com")
    dataset_id = create_dataset(client, token)
    mark_dataset_valid(client, dataset_id)
    monkeypatch.setattr("app.api.routes.avatars.create_avatar_pipeline.delay", Mock())

    response = client.post(
        "/api/v1/avatars",
        headers=auth_headers(token),
        json={"dataset_id": dataset_id, "name": "Founder Clone"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "CONSENT_VIDEO_REQUIRED"


def test_create_consent_upload_url(client, monkeypatch) -> None:
    token = signup(client, "owner@example.com")

    class FakeStorage:
        bucket = "test-bucket"

        def create_avatar_consent_key(self, user_id, filename):
            return f"user/{user_id}/avatar-consents/test/consent.mp4"

        def create_signed_upload_url(self, storage_key, content_type, size_bytes, file_type):
            assert file_type == "consent_video"
            assert content_type == "video/mp4"
            assert size_bytes == 123
            return "https://upload.example.com/consent"

    monkeypatch.setattr("app.api.routes.avatars.StorageService", FakeStorage)

    response = client.post(
        "/api/v1/avatars/consent-upload-url",
        headers=auth_headers(token),
        json={"filename": "consent.mp4", "content_type": "video/mp4", "size_bytes": 123},
    )

    assert response.status_code == 200
    assert response.json()["file_type"] == "consent_video"
    assert response.json()["upload_url"] == "https://upload.example.com/consent"


def test_avatar_access_is_user_isolated(client, monkeypatch) -> None:
    owner_token = signup(client, "owner@example.com")
    other_token = signup(client, "other@example.com")
    dataset_id = create_dataset(client, owner_token)
    mark_dataset_valid(client, dataset_id)
    monkeypatch.setattr("app.api.routes.avatars.create_avatar_pipeline.delay", Mock())
    monkeypatch.setattr("app.api.routes.avatars.StorageService.verify_object_exists", Mock())
    user_id = get_user_id(client, "owner@example.com")
    set_entitlement(client, user_id)
    avatar_id = client.post(
        "/api/v1/avatars",
        headers=auth_headers(owner_token),
        json={
            "dataset_id": dataset_id,
            "name": "Founder Clone",
            "consent_video_storage_key": f"user/{user_id}/avatar-consents/one/consent.mp4",
        },
    ).json()["avatar"]["id"]

    response = client.get(f"/api/v1/avatars/{avatar_id}", headers=auth_headers(other_token))

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "RESOURCE_FORBIDDEN"


def test_retry_only_failed_avatar(client, monkeypatch) -> None:
    token = signup(client, "owner@example.com")
    dataset_id = create_dataset(client, token)
    mark_dataset_valid(client, dataset_id)
    monkeypatch.setattr("app.api.routes.avatars.create_avatar_pipeline.delay", Mock())
    monkeypatch.setattr("app.api.routes.avatars.StorageService.verify_object_exists", Mock())
    user_id = get_user_id(client, "owner@example.com")
    set_entitlement(client, user_id)
    avatar_id = client.post(
        "/api/v1/avatars",
        headers=auth_headers(token),
        json={
            "dataset_id": dataset_id,
            "name": "Founder Clone",
            "consent_video_storage_key": f"user/{user_id}/avatar-consents/one/consent.mp4",
        },
    ).json()["avatar"]["id"]

    response = client.post(f"/api/v1/avatars/{avatar_id}/retry", headers=auth_headers(token))

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "AVATAR_RETRY_NOT_ALLOWED"
