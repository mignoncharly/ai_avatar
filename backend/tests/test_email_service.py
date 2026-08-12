import pytest

from app.config import settings
from app.core.errors import AppError
from app.services.email_service import EmailService


class FakeBrevoResponse:
    status_code = 201

    def raise_for_status(self) -> None:
        return None


class FakeBrevoClient:
    def __init__(self, sent: list[dict[str, object]]) -> None:
        self.sent = sent

    def __enter__(self) -> "FakeBrevoClient":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        return None

    def post(self, url: str, headers: dict[str, str], json: dict[str, object]) -> FakeBrevoResponse:
        self.sent.append({"url": url, "headers": headers, "json": json})
        return FakeBrevoResponse()


def enable_email(monkeypatch) -> None:
    monkeypatch.setattr(settings, "email_delivery_enabled", True)
    monkeypatch.setattr(settings, "email_provider", "brevo")
    monkeypatch.setattr(settings, "email_from_address", "no-reply@example.com")
    monkeypatch.setattr(settings, "email_from_name", "ItsMe")
    monkeypatch.setattr(settings, "email_reply_to_address", "support@example.com")
    monkeypatch.setattr(settings, "brevo_api_key", "brevo-secret")
    monkeypatch.setattr(settings, "frontend_url", "https://app.example.com")


def test_brevo_password_reset_email_uses_api_key_and_single_use_link(monkeypatch) -> None:
    sent: list[dict[str, object]] = []
    enable_email(monkeypatch)
    monkeypatch.setattr("app.services.email_service.httpx.Client", lambda timeout: FakeBrevoClient(sent))

    EmailService().send_password_reset("user@example.com", "reset-token")

    assert len(sent) == 1
    request = sent[0]
    payload = request["json"]
    assert request["headers"]["api-key"] == "brevo-secret"
    assert payload["sender"] == {"name": "ItsMe", "email": "no-reply@example.com"}
    assert payload["replyTo"] == {"email": "support@example.com"}
    assert payload["to"] == [{"email": "user@example.com"}]
    assert payload["subject"] == "Reset your ItsMe password"
    assert "https://app.example.com/en/reset-password?token=reset-token" in payload["textContent"]


def test_brevo_email_verification_can_use_french_locale(monkeypatch) -> None:
    sent: list[dict[str, object]] = []
    enable_email(monkeypatch)
    monkeypatch.setattr("app.services.email_service.httpx.Client", lambda timeout: FakeBrevoClient(sent))

    EmailService().send_email_verification("user@example.com", "verify-token", locale="fr")

    payload = sent[0]["json"]
    assert payload["subject"] == "Vérifiez votre e-mail ItsMe"
    assert "https://app.example.com/fr/verify-email?token=verify-token" in payload["textContent"]


def test_email_delivery_disabled_does_not_call_provider(monkeypatch) -> None:
    monkeypatch.setattr(settings, "email_delivery_enabled", False)

    def blocked_client(timeout):
        raise AssertionError("provider should not be called when email delivery is disabled")

    monkeypatch.setattr("app.services.email_service.httpx.Client", blocked_client)

    EmailService().send_email_verification("user@example.com", "verification-token")


def test_enabled_email_requires_brevo_secret_and_sender(monkeypatch) -> None:
    enable_email(monkeypatch)
    monkeypatch.setattr(settings, "brevo_api_key", "")

    with pytest.raises(AppError) as exc_info:
        EmailService().send_password_reset("user@example.com", "reset-token")

    assert exc_info.value.code == "EMAIL_DELIVERY_NOT_CONFIGURED"
    assert "BREVO_API_KEY" in exc_info.value.message
