import uuid
from pathlib import Path

from app.db.session import get_db
from app.repositories.avatar_repository import AvatarRepository
from app.repositories.dataset_repository import DatasetRepository
from app.services.avatar_orchestrator import AvatarOrchestrator


class FakeStorage:
    bucket = "test-bucket"

    def download_to_temp_file(self, storage_key: str, suffix: str) -> Path:
        path = Path("fake-audio.wav")
        path.write_bytes(b"audio")
        return path

    def create_signed_download_url(self, storage_key: str, expires_in_seconds: int = 3600) -> str:
        return f"https://example.com/{storage_key}"


class LeakyFailingStorage(FakeStorage):
    def download_to_temp_file(self, storage_key: str, suffix: str) -> Path:
        raise RuntimeError("bucket=private-media service-role-secret https://signed.example/video.mp4?token=signed-token")


class FakeVoiceService:
    def create_cloned_voice(self, name: str, audio_path: Path) -> str:
        assert audio_path.exists()
        return "eleven_voice_123"


class FailingVoiceService:
    def create_cloned_voice(self, name: str, audio_path: Path) -> str:
        raise AssertionError("voice clone should not be called when voice ID already exists")


class FakeVideoService:
    def create_digital_twin(
        self,
        avatar_name: str,
        training_footage_url: str,
        video_consent_url: str,
        callback_id: str,
    ) -> str:
        assert training_footage_url.startswith("https://example.com/")
        assert video_consent_url.endswith("/avatar-consents/one/consent.mp4")
        assert uuid.UUID(callback_id)
        return "heygen_avatar_123"

    def get_digital_twin_status(self, heygen_avatar_id: str) -> str:
        assert heygen_avatar_id == "heygen_avatar_123"
        return "ready"


def test_avatar_orchestrator_updates_provider_ids_and_ready_status(client) -> None:
    token_response = client.post(
        "/api/v1/auth/signup",
        json={"email": "owner@example.com", "password": "Str0ngPass!23"},
    )
    user_id = uuid.UUID(token_response.json()["user"]["id"])

    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        dataset = DatasetRepository(session).create(
            dataset_id=uuid.uuid4(),
            user_id=user_id,
            video_storage_key=f"user/{user_id}/datasets/one/video/original.mp4",
            audio_storage_key=f"user/{user_id}/datasets/one/audio/original.wav",
            bucket="test-bucket",
        )
        DatasetRepository(session).update_validation(dataset, "valid", {"passed": True})
        avatar = AvatarRepository(session).create(
            user_id,
            dataset.id,
            "Founder Clone",
            consent_video_storage_key=f"user/{user_id}/avatar-consents/one/consent.mp4",
        )

        result = AvatarOrchestrator(
            session,
            storage=FakeStorage(),
            voice_service=FakeVoiceService(),
            video_service=FakeVideoService(),
        ).run_avatar_creation(avatar.id)

        assert result.status == "ready"
        assert result.elevenlabs_voice_id == "eleven_voice_123"
        assert result.heygen_avatar_id == "heygen_avatar_123"
    finally:
        db_generator.close()


def test_avatar_orchestrator_resumes_after_voice_creation_without_duplicate_clone(client) -> None:
    token_response = client.post(
        "/api/v1/auth/signup",
        json={"email": "owner@example.com", "password": "Str0ngPass!23"},
    )
    user_id = uuid.UUID(token_response.json()["user"]["id"])

    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        dataset = DatasetRepository(session).create(
            dataset_id=uuid.uuid4(),
            user_id=user_id,
            video_storage_key=f"user/{user_id}/datasets/one/video/original.mp4",
            audio_storage_key=f"user/{user_id}/datasets/one/audio/original.wav",
            bucket="test-bucket",
        )
        DatasetRepository(session).update_validation(dataset, "valid", {"passed": True})
        avatar = AvatarRepository(session).create(
            user_id,
            dataset.id,
            "Founder Clone",
            consent_video_storage_key=f"user/{user_id}/avatar-consents/one/consent.mp4",
        )
        AvatarRepository(session).set_voice_id(avatar, "existing_voice_123")

        result = AvatarOrchestrator(
            session,
            storage=FakeStorage(),
            voice_service=FailingVoiceService(),
            video_service=FakeVideoService(),
        ).run_avatar_creation(avatar.id)

        assert result.status == "ready"
        assert result.elevenlabs_voice_id == "existing_voice_123"
        assert result.heygen_avatar_id == "heygen_avatar_123"
        assert result.provider_state["elevenlabs_voice_clone"]["status"] == "resumed"
    finally:
        db_generator.close()


def test_avatar_orchestrator_failure_reason_is_sanitized(client) -> None:
    token_response = client.post(
        "/api/v1/auth/signup",
        json={"email": "owner@example.com", "password": "Str0ngPass!23"},
    )
    user_id = uuid.UUID(token_response.json()["user"]["id"])

    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        dataset = DatasetRepository(session).create(
            dataset_id=uuid.uuid4(),
            user_id=user_id,
            video_storage_key=f"user/{user_id}/datasets/one/video/original.mp4",
            audio_storage_key=f"user/{user_id}/datasets/one/audio/original.wav",
            bucket="test-bucket",
        )
        avatar = AvatarRepository(session).create(
            user_id,
            dataset.id,
            "Founder Clone",
            consent_video_storage_key=f"user/{user_id}/avatar-consents/one/consent.mp4",
        )

        result = AvatarOrchestrator(
            session,
            storage=LeakyFailingStorage(),
            voice_service=FakeVoiceService(),
            video_service=FakeVideoService(),
        ).run_avatar_creation(avatar.id)

        assert result.status == "failed"
        assert result.failure_reason == "Avatar creation failed while processing provider or storage resources."
        assert "service-role-secret" not in result.failure_reason
        assert "signed-token" not in result.failure_reason
        assert "private-media" not in result.failure_reason
    finally:
        db_generator.close()
