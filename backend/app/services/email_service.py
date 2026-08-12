import hashlib
import html
import logging
from dataclasses import dataclass
from urllib.parse import urlencode

import httpx

from app.config import settings
from app.core.errors import AppError
from app.core.i18n import email_copy, normalize_locale
from app.services.metrics_service import increment_event

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EmailMessage:
    to_email: str
    subject: str
    html_content: str
    text_content: str
    template: str
    token: str | None = None


class EmailService:
    def send_email_verification(self, to_email: str, token: str | None, locale: str = "en") -> None:
        if not token:
            return
        verification_url = self._frontend_url("/verify-email", {"token": token, "locale": locale})
        safe_url = html.escape(verification_url, quote=True)
        copy = email_copy("email_verification", locale)
        message = EmailMessage(
            to_email=to_email,
            subject=copy["subject"],
            template="email_verification",
            token=token,
            text_content=(
                f'{copy["text"]}\n\n'
                f"{verification_url}\n\n"
                f'{copy["note"]}'
            ),
            html_content=(
                f'<h1>{html.escape(copy["heading"])}</h1>'
                f'<p>{html.escape(copy["intro"])}</p>'
                f'<p><a href="{safe_url}">{html.escape(copy["button"])}</a></p>'
                f'<p>{html.escape(copy["note"])}</p>'
            ),
        )
        self._send(message)

    def send_password_reset(self, to_email: str, token: str | None, locale: str = "en") -> None:
        if not token:
            return
        reset_url = self._frontend_url("/reset-password", {"token": token, "locale": locale})
        safe_url = html.escape(reset_url, quote=True)
        copy = email_copy("password_reset", locale)
        message = EmailMessage(
            to_email=to_email,
            subject=copy["subject"],
            template="password_reset",
            token=token,
            text_content=(
                f'{copy["text"]}\n\n'
                f"{reset_url}\n\n"
                f'{copy["note"]}'
            ),
            html_content=(
                f'<h1>{html.escape(copy["heading"])}</h1>'
                f'<p>{html.escape(copy["intro"])}</p>'
                f'<p><a href="{safe_url}">{html.escape(copy["button"])}</a></p>'
                f'<p>{html.escape(copy["note"])}</p>'
            ),
        )
        self._send(message)

    def _send(self, message: EmailMessage) -> None:
        if not settings.email_delivery_enabled:
            return
        self._validate_configuration()
        if settings.email_provider.lower() != "brevo":
            raise AppError("EMAIL_PROVIDER_UNSUPPORTED", "Configured email provider is not supported.", 503)

        payload: dict[str, object] = {
            "sender": {"name": settings.email_from_name, "email": settings.email_from_address},
            "to": [{"email": message.to_email}],
            "subject": message.subject,
            "htmlContent": message.html_content,
            "textContent": message.text_content,
        }
        if settings.email_reply_to_address:
            payload["replyTo"] = {"email": settings.email_reply_to_address}

        headers = {
            "accept": "application/json",
            "api-key": settings.brevo_api_key,
            "content-type": "application/json",
        }

        try:
            with httpx.Client(timeout=settings.email_timeout_seconds) as client:
                response = client.post(str(settings.brevo_api_url), headers=headers, json=payload)
                response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            self._record_failure(message, status_code=status_code)
            raise AppError("EMAIL_DELIVERY_FAILED", "Email delivery is temporarily unavailable.", 503) from exc
        except httpx.RequestError as exc:
            self._record_failure(message)
            raise AppError("EMAIL_DELIVERY_FAILED", "Email delivery is temporarily unavailable.", 503) from exc

        increment_event("email_delivery_success", provider="brevo", template=message.template)

    def _validate_configuration(self) -> None:
        missing = []
        if not settings.brevo_api_key:
            missing.append("BREVO_API_KEY")
        if not settings.email_from_address:
            missing.append("EMAIL_FROM_ADDRESS")
        if missing:
            raise AppError("EMAIL_DELIVERY_NOT_CONFIGURED", f"Missing email settings: {', '.join(missing)}", 503)

    def _record_failure(self, message: EmailMessage, status_code: int | None = None) -> None:
        token_hash = hashlib.sha256(message.token.encode("utf-8")).hexdigest()[:12] if message.token else ""
        increment_event("email_delivery_failure", provider="brevo", template=message.template)
        logger.warning(
            "email delivery failed",
            extra={
                "provider": "brevo",
                "template": message.template,
                "status_code": status_code,
                "token_hash": token_hash,
            },
        )

    def _frontend_url(self, path: str, params: dict[str, str]) -> str:
        base_url = str(settings.frontend_url).rstrip("/")
        locale = normalize_locale(params.pop("locale", None))
        return f"{base_url}/{locale}{path}?{urlencode(params)}"
