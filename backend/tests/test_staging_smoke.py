import hashlib
import hmac
import json
import time
import uuid
from pathlib import Path

from app.config import settings
from app.db.session import get_db
from app.repositories.avatar_repository import AvatarRepository
from app.repositories.dataset_repository import DatasetRepository
from app.services.avatar_orchestrator import AvatarOrchestrator
from app.services.video_orchestrator import VideoOrchestrator


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def stripe_signature(payload: bytes, secret: str) -> str:
    timestamp = int(time.time())
    signed_payload = f"{timestamp}.".encode("utf-8") + payload
    signature = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={signature}"


class SmokeAvatarStorage:
    def download_to_temp_file(self, storage_key: str, suffix: str) -> Path:
        path = Path("smoke-audio.wav")
        path.write_bytes(b"audio")
        return path

    def create_signed_download_url(self, storage_key: str, expires_in_seconds: int = 3600) -> str:
        return f"https://storage.example/{storage_key}"


class SmokeVoice:
    def create_cloned_voice(self, name: str, audio_path: Path) -> str:
        assert audio_path.exists()
        return "smoke_voice_123"

    def generate_speech_audio(self, voice_id: str, text: str) -> bytes:
        assert voice_id == "smoke_voice_123"
        assert text
        return b"speech-audio"


class SmokeVideoProvider:
    def create_digital_twin(
        self,
        avatar_name: str,
        training_footage_url: str,
        video_consent_url: str,
        callback_id: str,
    ) -> str:
        assert training_footage_url.startswith("https://storage.example/")
        assert video_consent_url.startswith("https://storage.example/")
        assert uuid.UUID(callback_id)
        return "smoke_avatar_123"

    def get_digital_twin_status(self, heygen_avatar_id: str) -> str:
        assert heygen_avatar_id == "smoke_avatar_123"
        return "ready"

    def create_avatar_video(self, avatar_id: str, audio_url: str, title: str) -> str:
        assert avatar_id == "smoke_avatar_123"
        assert audio_url.startswith("https://storage.example/")
        return "smoke_video_123"

    def get_avatar_video_status(self, heygen_video_id: str) -> dict[str, str | None]:
        assert heygen_video_id == "smoke_video_123"
        return {"status": "done", "video_url": "https://provider.example/final.mp4", "error": None}

    def download_url(self, url: str) -> bytes:
        assert url == "https://provider.example/final.mp4"
        return b"final-video"


class SmokeVideoStorage:
    def create_video_audio_key(self, user_id, video_id):
        return f"user/{user_id}/audio/{video_id}/voice.mp3"

    def upload_bytes(self, storage_key: str, content: bytes, content_type: str) -> str:
        assert content
        return f"supabase://smoke-bucket/{storage_key}"

    def create_signed_download_url(self, storage_key: str, expires_in_seconds: int = 3600) -> str:
        return f"https://storage.example/{storage_key}"

    def create_final_video_key(self, user_id, video_id):
        return f"user/{user_id}/videos/{video_id}/final.mp4"


def test_staging_smoke_signup_checkout_webhook_onboarding_and_mocked_video(client, monkeypatch) -> None:
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_smoke")
    monkeypatch.setattr(settings, "stripe_pro_price_id", "price_pro_smoke")

    signup_response = client.post(
        "/api/v1/auth/signup",
        json={"email": "smoke@example.com", "password": "Str0ngPass!23"},
    )
    token = signup_response.json()["access_token"]
    user_id = signup_response.json()["user"]["id"]

    verification_response = client.post(
        "/api/v1/auth/email-verification/request",
        headers=auth_headers(token),
    )
    verification_token = verification_response.json()["verification_token"]
    assert client.post("/api/v1/auth/email-verification/confirm", json={"token": verification_token}).status_code == 200

    def fake_checkout(self, params):
        assert ("mode", "subscription") in params
        assert ("line_items[0][price]", "price_pro_smoke") in params
        return "https://checkout.stripe.test/smoke"

    monkeypatch.setattr("app.services.stripe_service.StripeService.create_checkout_session", fake_checkout)
    checkout_response = client.post(
        "/api/v1/billing/checkout/subscription",
        headers=auth_headers(token),
        json={"plan_code": "pro"},
    )
    assert checkout_response.json()["checkout_url"] == "https://checkout.stripe.test/smoke"

    stripe_payload = {
        "id": "evt_smoke_checkout",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "id": "cs_smoke",
                "customer": "cus_smoke",
                "subscription": "sub_smoke",
                "metadata": {
                    "purchase_type": "subscription",
                    "user_id": user_id,
                    "plan_code": "pro",
                    "trial_enabled": "true",
                },
            }
        },
    }
    raw_payload = json.dumps(stripe_payload, separators=(",", ":")).encode()
    webhook_response = client.post(
        "/api/v1/billing/webhook/stripe",
        content=raw_payload,
        headers={"Stripe-Signature": stripe_signature(raw_payload, "whsec_smoke")},
    )
    assert webhook_response.status_code == 200

    summary_response = client.get("/api/v1/billing/summary", headers=auth_headers(token))
    assert summary_response.json()["plan"] == "pro"
    assert summary_response.json()["subscription_status"] == "trialing"
    assert summary_response.json()["credits_balance"] == 600

    dataset_response = client.post(
        "/api/v1/datasets",
        headers=auth_headers(token),
        json={"video_filename": "dataset-video.mp4", "audio_filename": "dataset-audio.wav"},
    )
    dataset_id = dataset_response.json()["id"]
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        dataset = DatasetRepository(session).get_by_id(uuid.UUID(dataset_id))
        DatasetRepository(session).update_validation(dataset, "valid", {"passed": True, "checks": []})
    finally:
        db_generator.close()

    monkeypatch.setattr("app.api.routes.avatars.StorageService.verify_object_exists", lambda self, storage_key: None)
    monkeypatch.setattr("app.api.routes.avatars.create_avatar_pipeline.delay", lambda *args, **kwargs: None)
    avatar_response = client.post(
        "/api/v1/avatars",
        headers=auth_headers(token),
        json={
            "dataset_id": dataset_id,
            "name": "Smoke Avatar",
            "consent_video_storage_key": f"user/{user_id}/avatar-consents/smoke/consent.mp4",
        },
    )
    avatar_id = avatar_response.json()["avatar"]["id"]

    db_generator = db_override()
    session = next(db_generator)
    try:
        avatar = AvatarOrchestrator(
            session,
            storage=SmokeAvatarStorage(),
            voice_service=SmokeVoice(),
            video_service=SmokeVideoProvider(),
        ).run_avatar_creation(uuid.UUID(avatar_id))
        assert avatar.status == "ready"
        assert avatar.elevenlabs_voice_id == "smoke_voice_123"
        assert avatar.heygen_avatar_id == "smoke_avatar_123"
    finally:
        db_generator.close()

    monkeypatch.setattr("app.api.routes.videos.generate_video_pipeline.delay", lambda *args, **kwargs: None)
    video_response = client.post(
        "/api/v1/videos",
        headers=auth_headers(token),
        json={
            "avatar_id": avatar_id,
            "input_type": "script",
            "script": "This smoke test script verifies the mocked provider video generation path.",
        },
    )
    video_id = video_response.json()["video"]["id"]

    db_generator = db_override()
    session = next(db_generator)
    try:
        video = VideoOrchestrator(
            session,
            voice_service=SmokeVoice(),
            video_service=SmokeVideoProvider(),
            storage=SmokeVideoStorage(),
        ).run_video_generation(uuid.UUID(video_id))
        assert video.status == "done"
        assert video.heygen_video_id == "smoke_video_123"
        assert video.video_storage_key.endswith("/final.mp4")
    finally:
        db_generator.close()

    final_summary_response = client.get("/api/v1/billing/summary", headers=auth_headers(token))
    assert final_summary_response.json()["credits_balance"] == 596
