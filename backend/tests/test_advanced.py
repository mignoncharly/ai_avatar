import hashlib
import hmac
import socket
import json
import uuid
from datetime import datetime, timezone

from app.config import settings
from app.db.session import get_db
from app.middleware.rate_limit import reset_memory_rate_limits
from app.models.api_key import ApiKey
from app.models.api_key_usage_event import ApiKeyUsageEvent
from app.models.user import User
from app.models.webhook_delivery import WebhookDelivery
from app.models.webhook_subscription import WebhookSubscription
from app.services.webhook_service import WebhookService, _enforce_max_response_size


def signup(client, email: str, password: str = "Str0ngPass!23") -> tuple[str, str]:
    response = client.post("/api/v1/auth/signup", json={"email": email, "password": password})
    assert response.status_code == 201
    payload = response.json()
    return payload["access_token"], payload["user"]["id"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def make_pro(client, user_id: str) -> None:
    set_entitlement(client, user_id, "pro", "active")


def set_entitlement(client, user_id: str, plan: str, status: str) -> None:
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


def test_template_generation_is_multilingual(client, monkeypatch) -> None:
    token, _ = signup(client, "owner@example.com")

    response = client.post(
        "/api/v1/templates",
        headers=auth_headers(token),
        json={
            "name": "Launch",
            "language": "Spanish",
            "template": "Hook, benefits, call to action.",
            "is_public": False,
        },
    )

    assert response.status_code == 201
    template = response.json()

    def fake_generate(self, topic, language="English", template=None):
        assert language == "Spanish"
        assert "Hook" in template
        return "Guion en espanol"

    monkeypatch.setattr("app.api.routes.scripts.LLMService.generate_script_from_topic", fake_generate)

    script_response = client.post(
        "/api/v1/scripts/generate",
        headers=auth_headers(token),
        json={"topic": "new product", "language": template["language"], "template": template["template"]},
    )

    assert script_response.status_code == 200
    assert script_response.json()["script"] == "Guion en espanol"


def test_team_rbac_blocks_non_manager_member_changes(client) -> None:
    owner_token, owner_id = signup(client, "owner@example.com")
    editor_token, _ = signup(client, "editor@example.com")
    signup(client, "viewer@example.com")
    make_pro(client, owner_id)

    team = client.post("/api/v1/teams", headers=auth_headers(owner_token), json={"name": "Agency"}).json()
    add_editor = client.post(
        f"/api/v1/teams/{team['id']}/members",
        headers=auth_headers(owner_token),
        json={"email": "editor@example.com", "role": "editor"},
    )
    forbidden = client.post(
        f"/api/v1/teams/{team['id']}/members",
        headers=auth_headers(editor_token),
        json={"email": "viewer@example.com", "role": "viewer"},
    )

    assert add_editor.status_code == 201
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "TEAM_FORBIDDEN"


def test_free_user_cannot_create_team_directly(client) -> None:
    token, _ = signup(client, "free-team@example.com")

    response = client.post("/api/v1/teams", headers=auth_headers(token), json={"name": "Agency"})

    assert response.status_code == 402
    assert response.json()["error"]["code"] == "SUBSCRIPTION_REQUIRED"


def test_public_api_key_requires_pro_plan(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")
    make_pro(client, user_id)

    key_response = client.post(
        "/api/v1/api-keys",
        headers=auth_headers(token),
        json={"name": "Automation"},
    )
    api_token = key_response.json()["token"]

    monkeypatch.setattr(
        "app.api.public.scripts.LLMService.generate_script_from_topic",
        lambda self, topic, language="English", template=None: f"{language}: {topic}",
    )
    response = client.post(
        "/api/v1/public/scripts/generate",
        headers={"Authorization": f"Bearer {api_token}"},
        json={"topic": "agency workflow", "language": "French"},
    )

    assert key_response.status_code == 201
    assert response.status_code == 200
    assert response.json()["script"] == "French: agency workflow"
    list_response = client.get("/api/v1/api-keys", headers=auth_headers(token))
    usage_response = client.get("/api/v1/api-keys/usage", headers=auth_headers(token))
    assert list_response.status_code == 200
    assert list_response.json()[0]["fingerprint"]
    assert list_response.json()[0]["last_used_at"] is not None
    assert usage_response.status_code == 200
    assert usage_response.json()[0]["endpoint"] == "public.scripts.generate"
    assert usage_response.json()[0]["units"] == 1

    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        events = session.query(ApiKeyUsageEvent).all()
        assert len(events) == 1
        assert events[0].endpoint == "public.scripts.generate"
        assert events[0].units == 1
    finally:
        db_generator.close()


def test_public_api_key_creation_requires_active_pro_entitlement(client) -> None:
    free_token, _ = signup(client, "free-api@example.com")
    creator_token, creator_id = signup(client, "creator-api@example.com")
    canceled_token, canceled_id = signup(client, "canceled-api@example.com")
    set_entitlement(client, creator_id, "creator", "active")
    set_entitlement(client, canceled_id, "pro", "canceled")

    free_response = client.post("/api/v1/api-keys", headers=auth_headers(free_token), json={"name": "Free"})
    creator_response = client.post("/api/v1/api-keys", headers=auth_headers(creator_token), json={"name": "Creator"})
    canceled_response = client.post("/api/v1/api-keys", headers=auth_headers(canceled_token), json={"name": "Canceled"})

    assert free_response.status_code == 402
    assert free_response.json()["error"]["code"] == "SUBSCRIPTION_REQUIRED"
    assert creator_response.status_code == 403
    assert creator_response.json()["error"]["code"] == "PLAN_FEATURE_FORBIDDEN"
    assert canceled_response.status_code == 402
    assert canceled_response.json()["error"]["code"] == "SUBSCRIPTION_REQUIRED"


def test_public_api_key_rate_limit_is_per_key(client, monkeypatch) -> None:
    reset_memory_rate_limits(skip_redis_seconds=5)
    monkeypatch.setattr(settings, "public_api_key_rate_limit_per_minute", 1)
    monkeypatch.setattr(settings, "public_api_user_rate_limit_per_minute", 10)
    token, user_id = signup(client, "owner@example.com")
    make_pro(client, user_id)
    key_response = client.post(
        "/api/v1/api-keys",
        headers=auth_headers(token),
        json={"name": "Automation"},
    )
    api_token = key_response.json()["token"]
    monkeypatch.setattr(
        "app.api.public.scripts.LLMService.generate_script_from_topic",
        lambda self, topic, language="English", template=None: f"{language}: {topic}",
    )

    first_response = client.post(
        "/api/v1/public/scripts/generate",
        headers={"Authorization": f"Bearer {api_token}"},
        json={"topic": "agency workflow", "language": "French"},
    )
    second_response = client.post(
        "/api/v1/public/scripts/generate",
        headers={"Authorization": f"Bearer {api_token}"},
        json={"topic": "agency workflow", "language": "French"},
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 429
    assert second_response.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"


def test_public_api_key_monthly_quota_is_enforced(client, monkeypatch) -> None:
    reset_memory_rate_limits(skip_redis_seconds=5)
    monkeypatch.setattr(settings, "public_api_key_rate_limit_per_minute", 10)
    monkeypatch.setattr(settings, "public_api_user_rate_limit_per_minute", 10)
    monkeypatch.setattr(settings, "pro_api_key_monthly_quota", 1)
    token, user_id = signup(client, "owner@example.com")
    make_pro(client, user_id)
    key_response = client.post(
        "/api/v1/api-keys",
        headers=auth_headers(token),
        json={"name": "Automation"},
    )
    api_token = key_response.json()["token"]
    monkeypatch.setattr(
        "app.api.public.scripts.LLMService.generate_script_from_topic",
        lambda self, topic, language="English", template=None: f"{language}: {topic}",
    )

    first_response = client.post(
        "/api/v1/public/scripts/generate",
        headers={"Authorization": f"Bearer {api_token}"},
        json={"topic": "agency workflow", "language": "French"},
    )
    second_response = client.post(
        "/api/v1/public/scripts/generate",
        headers={"Authorization": f"Bearer {api_token}"},
        json={"topic": "agency workflow", "language": "French"},
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 429
    assert second_response.json()["error"]["code"] == "API_KEY_QUOTA_EXCEEDED"


def test_disabled_and_deleted_public_api_keys_fail(client) -> None:
    token, user_id = signup(client, "owner@example.com")
    make_pro(client, user_id)
    disabled_key_response = client.post(
        "/api/v1/api-keys",
        headers=auth_headers(token),
        json={"name": "Disabled"},
    )
    deleted_key_response = client.post(
        "/api/v1/api-keys",
        headers=auth_headers(token),
        json={"name": "Deleted"},
    )

    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        key = session.get(ApiKey, uuid.UUID(disabled_key_response.json()["api_key"]["id"]))
        key.enabled = False
        session.add(key)
        session.commit()
    finally:
        db_generator.close()

    delete_response = client.delete(
        f"/api/v1/api-keys/{deleted_key_response.json()['api_key']['id']}",
        headers=auth_headers(token),
    )
    disabled_response = client.post(
        "/api/v1/public/scripts/generate",
        headers={"Authorization": f"Bearer {disabled_key_response.json()['token']}"},
        json={"topic": "agency workflow", "language": "French"},
    )
    deleted_response = client.post(
        "/api/v1/public/scripts/generate",
        headers={"Authorization": f"Bearer {deleted_key_response.json()['token']}"},
        json={"topic": "agency workflow", "language": "French"},
    )

    assert delete_response.status_code == 204
    assert disabled_response.status_code == 401
    assert disabled_response.json()["error"]["code"] == "INVALID_API_KEY"
    assert deleted_response.status_code == 401
    assert deleted_response.json()["error"]["code"] == "INVALID_API_KEY"


def test_webhook_dispatch_signs_payload(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")
    create_response = client.post(
        "/api/v1/webhooks",
        headers=auth_headers(token),
        json={"target_url": "https://example.com/hook", "events": ["video.completed"]},
    )
    secret = create_response.json()["signing_secret"]
    captured = {}

    def fake_post(url, content, headers):
        captured["url"] = url
        captured["content"] = content
        captured["headers"] = headers

    monkeypatch.setattr("app.services.webhook_service._post_webhook", fake_post)

    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        delivered = WebhookService(session).dispatch(uuid.UUID(user_id), "video.completed", {"video_id": "vid_123"})
    finally:
        db_generator.close()

    timestamp = captured["headers"]["X-Avatar-Pipeline-Timestamp"]
    expected = hmac.new(
        secret.encode("utf-8"),
        f"{timestamp}.".encode("utf-8") + captured["content"],
        hashlib.sha256,
    ).hexdigest()

    assert delivered == 1
    assert captured["url"] == "https://example.com/hook"
    assert captured["headers"]["X-Avatar-Pipeline-Signature"] == expected
    assert json.loads(captured["content"].decode("utf-8"))["event"] == "video.completed"


def test_webhook_dispatch_persists_delivery_history(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")
    create_response = client.post(
        "/api/v1/webhooks",
        headers=auth_headers(token),
        json={"target_url": "https://example.com/hook", "events": ["video.completed"]},
    )
    webhook_id = create_response.json()["webhook"]["id"]

    def fake_post(url, content, headers):
        return 204

    monkeypatch.setattr("app.services.webhook_service._post_webhook", fake_post)

    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        delivered = WebhookService(session).dispatch(uuid.UUID(user_id), "video.completed", {"video_id": "vid_123"})
    finally:
        db_generator.close()

    history_response = client.get("/api/v1/webhooks/deliveries", headers=auth_headers(token))
    webhook_history_response = client.get(f"/api/v1/webhooks/{webhook_id}/deliveries", headers=auth_headers(token))

    assert delivered == 1
    assert history_response.status_code == 200
    assert webhook_history_response.status_code == 200
    delivery = history_response.json()[0]
    assert delivery["webhook_subscription_id"] == webhook_id
    assert delivery["event_type"] == "video.completed"
    assert delivery["payload"] == {"video_id": "vid_123"}
    assert delivery["status"] == "succeeded"
    assert delivery["attempt_count"] == 1
    assert delivery["response_status_code"] == 204
    assert webhook_history_response.json()[0]["id"] == delivery["id"]


def test_webhook_delivery_retries_and_dead_letters(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")
    create_response = client.post(
        "/api/v1/webhooks",
        headers=auth_headers(token),
        json={"target_url": "https://example.com/hook", "events": ["video.completed"]},
    )

    def fake_post(url, content, headers):
        raise TimeoutError("target timed out")

    monkeypatch.setattr("app.services.webhook_service._post_webhook", fake_post)

    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        delivered = WebhookService(session).dispatch(uuid.UUID(user_id), "video.completed", {"video_id": "vid_123"})
        delivery = session.query(WebhookDelivery).one()
        assert delivered == 0
        assert delivery.status == "retrying"
        assert delivery.attempt_count == 1
        assert delivery.next_retry_at is not None

        service = WebhookService(session)
        service.deliver(delivery.id)
        session.refresh(delivery)
        assert delivery.status == "retrying"
        assert delivery.attempt_count == 2

        service.deliver(delivery.id)
        session.refresh(delivery)
        assert delivery.status == "dead_letter"
        assert delivery.attempt_count == 3
        assert delivery.next_retry_at is None
        assert delivery.dead_letter_reason == "TimeoutError"
    finally:
        db_generator.close()

    history_response = client.get(
        f"/api/v1/webhooks/{create_response.json()['webhook']['id']}/deliveries",
        headers=auth_headers(token),
    )
    assert history_response.json()[0]["status"] == "dead_letter"


def test_webhook_secret_is_encrypted_and_not_returned_by_list(client) -> None:
    token, _ = signup(client, "owner@example.com")
    create_response = client.post(
        "/api/v1/webhooks",
        headers=auth_headers(token),
        json={"target_url": "https://example.com/hook", "events": ["video.completed"]},
    )
    secret = create_response.json()["signing_secret"]
    webhook_id = uuid.UUID(create_response.json()["webhook"]["id"])

    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        webhook = session.get(WebhookSubscription, webhook_id)
        assert webhook.secret_ciphertext
        assert secret not in webhook.secret_ciphertext
        assert webhook.secret_fingerprint == hashlib.sha256(secret.encode("utf-8")).hexdigest()
    finally:
        db_generator.close()

    list_response = client.get("/api/v1/webhooks", headers=auth_headers(token))
    assert list_response.status_code == 200
    listed = list_response.json()[0]
    assert "signing_secret" not in listed
    assert "secret_ciphertext" not in listed
    assert listed["secret_fingerprint"] == hashlib.sha256(secret.encode("utf-8")).hexdigest()


def test_webhook_secret_rotation_signs_with_current_and_previous_secret(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")
    create_response = client.post(
        "/api/v1/webhooks",
        headers=auth_headers(token),
        json={"target_url": "https://example.com/hook", "events": ["video.completed"]},
    )
    old_secret = create_response.json()["signing_secret"]

    rotate_response = client.post(
        f"/api/v1/webhooks/{create_response.json()['webhook']['id']}/rotate",
        headers=auth_headers(token),
    )
    new_secret = rotate_response.json()["signing_secret"]
    captured = {}

    def fake_post(url, content, headers):
        captured["content"] = content
        captured["headers"] = headers

    monkeypatch.setattr("app.services.webhook_service._post_webhook", fake_post)

    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        delivered = WebhookService(session).dispatch(uuid.UUID(user_id), "video.completed", {"video_id": "vid_123"})
    finally:
        db_generator.close()

    timestamp = captured["headers"]["X-Avatar-Pipeline-Timestamp"]
    signed_payload = f"{timestamp}.".encode("utf-8") + captured["content"]
    expected_current = hmac.new(new_secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    expected_previous = hmac.new(old_secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()

    assert delivered == 1
    assert rotate_response.status_code == 200
    assert new_secret != old_secret
    assert captured["headers"]["X-Avatar-Pipeline-Signature"] == expected_current
    assert captured["headers"]["X-Avatar-Pipeline-Previous-Signature"] == expected_previous


def test_webhook_response_size_is_limited(monkeypatch) -> None:
    monkeypatch.setattr("app.services.webhook_service.settings.webhook_max_response_bytes", 4)

    class FakeResponse:
        headers = {"content-length": "5"}

        def iter_bytes(self):
            yield b""

    try:
        _enforce_max_response_size(FakeResponse())
    except Exception as exc:
        assert getattr(exc, "code", None) == "WEBHOOK_RESPONSE_TOO_LARGE"
    else:
        raise AssertionError("large webhook response should fail")


def test_webhook_delivery_rate_limit_stops_dispatch(client, monkeypatch) -> None:
    reset_memory_rate_limits(skip_redis_seconds=5)
    monkeypatch.setattr("app.services.webhook_service.settings.webhook_delivery_rate_limit_per_minute", 1)
    token, user_id = signup(client, "owner@example.com")
    for suffix in ("one", "two"):
        response = client.post(
            "/api/v1/webhooks",
            headers=auth_headers(token),
            json={"target_url": f"https://example.com/{suffix}", "events": ["video.completed"]},
        )
        assert response.status_code == 201

    captured = []

    def fake_post(url, content, headers):
        captured.append(url)

    monkeypatch.setattr("app.services.webhook_service._post_webhook", fake_post)

    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        delivered = WebhookService(session).dispatch(uuid.UUID(user_id), "video.completed", {"video_id": "vid_123"})
    finally:
        db_generator.close()

    assert delivered == 1
    assert len(captured) == 1


def test_webhook_create_rejects_ssrf_targets(client) -> None:
    token, _ = signup(client, "owner@example.com")

    for target_url, code in (
        ("http://example.com/hook", "WEBHOOK_URL_HTTPS_REQUIRED"),
        ("https://localhost/hook", "WEBHOOK_URL_FORBIDDEN"),
        ("https://127.0.0.1/hook", "WEBHOOK_URL_FORBIDDEN"),
        ("https://[::1]/hook", "WEBHOOK_URL_FORBIDDEN"),
        ("https://169.254.169.254/latest/meta-data", "WEBHOOK_URL_FORBIDDEN"),
        ("https://service.internal/hook", "WEBHOOK_URL_FORBIDDEN"),
    ):
        response = client.post(
            "/api/v1/webhooks",
            headers=auth_headers(token),
            json={"target_url": target_url, "events": ["video.completed"]},
        )

        assert response.status_code == 422
        assert response.json()["error"]["code"] == code


def test_webhook_create_rejects_private_dns_resolution(client, monkeypatch) -> None:
    token, _ = signup(client, "owner@example.com")

    def fake_getaddrinfo(host, port, type=0):
        return [(socket.AF_INET, socket.SOCK_STREAM, 0, "", ("10.0.0.10", port))]

    monkeypatch.setattr("app.security.webhook_targets.socket.getaddrinfo", fake_getaddrinfo)

    response = client.post(
        "/api/v1/webhooks",
        headers=auth_headers(token),
        json={"target_url": "https://customer.example/hook", "events": ["video.completed"]},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "WEBHOOK_URL_FORBIDDEN"


def test_webhook_dispatch_disables_target_that_rebinds_to_private_ip(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")

    create_response = client.post(
        "/api/v1/webhooks",
        headers=auth_headers(token),
        json={"target_url": "https://example.com/hook", "events": ["video.completed"]},
    )
    webhook_id = uuid.UUID(create_response.json()["webhook"]["id"])

    def fake_getaddrinfo(host, port, type=0):
        return [(socket.AF_INET, socket.SOCK_STREAM, 0, "", ("10.0.0.10", port))]

    monkeypatch.setattr("app.security.webhook_targets.socket.getaddrinfo", fake_getaddrinfo)
    monkeypatch.setattr("app.services.webhook_service._post_webhook", lambda *args, **kwargs: None)

    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        delivered = WebhookService(session).dispatch(uuid.UUID(user_id), "video.completed", {"video_id": "vid_123"})
        webhook = session.get(WebhookSubscription, webhook_id)
        assert webhook.enabled is False
    finally:
        db_generator.close()

    assert delivered == 0
