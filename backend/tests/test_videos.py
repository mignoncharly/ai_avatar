import uuid
from datetime import datetime, timezone
from unittest.mock import ANY, Mock

from app.db.session import get_db
from app.models.user import User
from app.repositories.avatar_repository import AvatarRepository
from app.repositories.dataset_repository import DatasetRepository
from app.repositories.video_repository import VideoRepository
from app.services.video_orchestrator import VideoOrchestrator


def signup(client, email: str, password: str = "Str0ngPass!23") -> tuple[str, str]:
    response = client.post("/api/v1/auth/signup", json={"email": email, "password": password})
    assert response.status_code == 201
    payload = response.json()
    return payload["access_token"], payload["user"]["id"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def seed_ready_avatar(
    client,
    user_id: str,
    credits: int = 50,
    plan: str = "starter",
    subscription_status: str = "trialing",
):
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        user = session.get(User, uuid.UUID(user_id))
        user.credits_balance = credits
        user.plan = plan
        user.subscription_status = subscription_status
        user.email_verified_at = datetime.now(timezone.utc)
        session.add(user)
        session.commit()
        dataset = DatasetRepository(session).create(
            dataset_id=uuid.uuid4(),
            user_id=uuid.UUID(user_id),
            video_storage_key=f"user/{user_id}/datasets/one/video/original.mp4",
            audio_storage_key=f"user/{user_id}/datasets/one/audio/original.wav",
            bucket="test-bucket",
        )
        DatasetRepository(session).update_validation(dataset, "valid", {"passed": True})
        avatar = AvatarRepository(session).create(uuid.UUID(user_id), dataset.id, "Founder Clone")
        avatar.elevenlabs_voice_id = "voice_123"
        avatar.heygen_avatar_id = "avatar_123"
        avatar.status = "ready"
        session.add(avatar)
        session.commit()
        session.refresh(avatar)
        return str(avatar.id)
    finally:
        db_generator.close()


def test_create_video_requires_ready_avatar_and_credits(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")
    avatar_id = seed_ready_avatar(client, user_id, credits=0)

    response = client.post(
        "/api/v1/videos",
        headers=auth_headers(token),
        json={"avatar_id": avatar_id, "input_type": "script", "script": "This is a test script for the video."},
    )

    assert response.status_code == 402
    assert response.json()["error"]["code"] == "INSUFFICIENT_CREDITS"


def test_create_video_queues_pipeline(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")
    avatar_id = seed_ready_avatar(client, user_id, credits=50)
    delay_mock = Mock()
    monkeypatch.setattr("app.api.routes.videos.generate_video_pipeline.delay", delay_mock)

    response = client.post(
        "/api/v1/videos",
        headers=auth_headers(token),
        json={"avatar_id": avatar_id, "input_type": "script", "script": "This is a test script for the video."},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["queued"] is True
    assert payload["video"]["status"] == "processing"
    assert payload["video"]["credits_used"] > 0
    delay_mock.assert_called_once_with(payload["video"]["id"], ANY)


def test_free_user_cannot_create_video_directly(client, monkeypatch) -> None:
    token, user_id = signup(client, "free@example.com")
    avatar_id = seed_ready_avatar(client, user_id, credits=50, plan="free", subscription_status="inactive")
    monkeypatch.setattr("app.api.routes.videos.generate_video_pipeline.delay", Mock())

    response = client.post(
        "/api/v1/videos",
        headers=auth_headers(token),
        json={"avatar_id": avatar_id, "input_type": "script", "script": "This is a test script for the video."},
    )

    assert response.status_code == 402
    assert response.json()["error"]["code"] == "SUBSCRIPTION_REQUIRED"


def test_canceled_user_cannot_create_video(client, monkeypatch) -> None:
    token, user_id = signup(client, "canceled@example.com")
    avatar_id = seed_ready_avatar(client, user_id, credits=50, plan="starter", subscription_status="canceled")
    monkeypatch.setattr("app.api.routes.videos.generate_video_pipeline.delay", Mock())

    response = client.post(
        "/api/v1/videos",
        headers=auth_headers(token),
        json={"avatar_id": avatar_id, "input_type": "script", "script": "This is a test script for the video."},
    )

    assert response.status_code == 402
    assert response.json()["error"]["code"] == "SUBSCRIPTION_REQUIRED"


def test_video_access_is_user_isolated(client, monkeypatch) -> None:
    owner_token, owner_id = signup(client, "owner@example.com")
    other_token, _ = signup(client, "other@example.com")
    avatar_id = seed_ready_avatar(client, owner_id, credits=50)
    monkeypatch.setattr("app.api.routes.videos.generate_video_pipeline.delay", Mock())
    video_id = client.post(
        "/api/v1/videos",
        headers=auth_headers(owner_token),
        json={"avatar_id": avatar_id, "input_type": "script", "script": "This is a test script for the video."},
    ).json()["video"]["id"]

    response = client.get(f"/api/v1/videos/{video_id}", headers=auth_headers(other_token))

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "RESOURCE_FORBIDDEN"


class FakeLLM:
    def generate_script_from_topic(self, topic: str) -> str:
        return f"Generated script about {topic}."


class FakeVoice:
    def generate_speech_audio(self, voice_id: str, text: str) -> bytes:
        assert voice_id == "voice_123"
        assert text
        return b"audio-bytes"


class FailingVoice:
    def generate_speech_audio(self, voice_id: str, text: str) -> bytes:
        raise AssertionError("speech generation should not be called when audio is already stored")


class FakeStorage:
    def create_video_audio_key(self, user_id, video_id):
        return f"user/{user_id}/audio/{video_id}/voice.mp3"

    def upload_bytes(self, storage_key: str, content: bytes, content_type: str) -> str:
        return f"supabase://test-bucket/{storage_key}"

    def create_signed_download_url(self, storage_key: str, expires_in_seconds: int = 3600) -> str:
        return f"https://example.com/{storage_key}"

    def create_final_video_key(self, user_id, video_id):
        return f"user/{user_id}/videos/{video_id}/final.mp4"


class FakeVideoProvider:
    def create_avatar_video(self, avatar_id: str, audio_url: str, title: str) -> str:
        assert avatar_id == "avatar_123"
        assert audio_url.startswith("https://example.com/")
        return "heygen_video_123"

    def get_avatar_video_status(self, heygen_video_id: str) -> dict[str, str | None]:
        return {"status": "done", "video_url": "https://provider.example/video.mp4", "error": None}

    def download_url(self, url: str) -> bytes:
        return b"video-bytes"


class FailingCreateVideoProvider(FakeVideoProvider):
    def create_avatar_video(self, avatar_id: str, audio_url: str, title: str) -> str:
        raise AssertionError("HeyGen video submission should not be called when video ID already exists")

    def get_avatar_video_status(self, heygen_video_id: str) -> dict[str, str | None]:
        assert heygen_video_id == "existing_heygen_video_123"
        return {"status": "done", "video_url": "https://provider.example/video.mp4", "error": None}


def test_video_orchestrator_marks_done_and_logs_usage(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")
    avatar_id = seed_ready_avatar(client, user_id, credits=50)
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        video = VideoRepository(session).create(
            user_id=uuid.UUID(user_id),
            avatar_id=uuid.UUID(avatar_id),
            input_type="topic",
            topic="launch planning",
            script="",
            credits_used=5,
        )

        result = VideoOrchestrator(
            session,
            llm_service=FakeLLM(),
            voice_service=FakeVoice(),
            video_service=FakeVideoProvider(),
            storage=FakeStorage(),
        ).run_video_generation(video.id)

        assert result.status == "done"
        assert result.heygen_video_id == "heygen_video_123"
        assert result.video_storage_key.endswith("/final.mp4")
        user = result.user
        assert user.credits_balance == 45
    finally:
        db_generator.close()


def test_video_orchestrator_resumes_after_heygen_submission_without_double_submit(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")
    avatar_id = seed_ready_avatar(client, user_id, credits=50)
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        video = VideoRepository(session).create(
            user_id=uuid.UUID(user_id),
            avatar_id=uuid.UUID(avatar_id),
            input_type="script",
            script="A script that already has audio and a submitted video.",
            credits_used=5,
        )
        VideoRepository(session).set_audio(video, "supabase://test-bucket/audio.mp3", "user/audio/existing.mp3")
        VideoRepository(session).set_heygen_video_id(video, "existing_heygen_video_123")

        result = VideoOrchestrator(
            session,
            voice_service=FailingVoice(),
            video_service=FailingCreateVideoProvider(),
            storage=FakeStorage(),
        ).run_video_generation(video.id)

        assert result.status == "done"
        assert result.heygen_video_id == "existing_heygen_video_123"
        assert result.provider_state["speech_audio"]["status"] == "resumed"
        assert result.provider_state["heygen_video"]["status"] == "resumed"
        user = result.user
        assert user.credits_balance == 45
    finally:
        db_generator.close()
