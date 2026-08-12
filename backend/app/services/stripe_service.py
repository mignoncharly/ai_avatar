import hashlib
import hmac
import json
import time
from typing import Any

import httpx

from app.config import settings
from app.core.errors import AppError


STRIPE_API_BASE_URL = "https://api.stripe.com/v1"


class StripeService:
    def __init__(self, secret_key: str | None = None, webhook_secret: str | None = None) -> None:
        self.secret_key = secret_key if secret_key is not None else settings.stripe_secret_key
        self.webhook_secret = webhook_secret if webhook_secret is not None else settings.stripe_webhook_secret

    def create_checkout_session(self, params: list[tuple[str, str]]) -> str:
        payload = self._post("/checkout/sessions", params)
        url = payload.get("url")
        if not isinstance(url, str) or not url:
            raise AppError("STRIPE_CHECKOUT_FAILED", "Stripe did not return a Checkout URL.", 502)
        return url

    def create_customer_portal_session(self, customer_id: str, return_url: str) -> str:
        payload = self._post(
            "/billing_portal/sessions",
            [("customer", customer_id), ("return_url", return_url)],
        )
        url = payload.get("url")
        if not isinstance(url, str) or not url:
            raise AppError("STRIPE_PORTAL_FAILED", "Stripe did not return a portal URL.", 502)
        return url

    def verify_webhook_payload(self, payload: bytes, signature_header: str | None) -> dict[str, Any]:
        if not self.webhook_secret:
            raise AppError("STRIPE_WEBHOOK_NOT_CONFIGURED", "Stripe webhook secret is not configured.", 503)
        if not signature_header:
            raise AppError("STRIPE_SIGNATURE_INVALID", "Stripe signature is missing.", 400)

        timestamp, signatures = self._parse_signature_header(signature_header)
        if abs(time.time() - timestamp) > 300:
            raise AppError("STRIPE_SIGNATURE_INVALID", "Stripe signature timestamp is outside tolerance.", 400)

        signed_payload = f"{int(timestamp)}.".encode("utf-8") + payload
        expected = hmac.new(self.webhook_secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
        if not any(hmac.compare_digest(expected, signature) for signature in signatures):
            raise AppError("STRIPE_SIGNATURE_INVALID", "Stripe signature is invalid.", 400)

        try:
            return json.loads(payload.decode("utf-8"))
        except json.JSONDecodeError as exc:
            raise AppError("STRIPE_WEBHOOK_INVALID_JSON", "Stripe webhook payload is not valid JSON.", 400) from exc

    def _post(self, path: str, params: list[tuple[str, str]]) -> dict[str, Any]:
        if not self.secret_key:
            raise AppError("STRIPE_NOT_CONFIGURED", "Stripe secret key is not configured.", 503)

        with httpx.Client(timeout=20.0) as client:
            response = client.post(
                f"{STRIPE_API_BASE_URL}{path}",
                auth=(self.secret_key, ""),
                data=params,
            )
        if response.status_code >= 400:
            raise AppError("STRIPE_REQUEST_FAILED", "Stripe request failed.", 502)
        return response.json()

    @staticmethod
    def _parse_signature_header(signature_header: str) -> tuple[float, list[str]]:
        timestamp: float | None = None
        signatures: list[str] = []
        for item in signature_header.split(","):
            key, _, value = item.partition("=")
            if key == "t":
                try:
                    timestamp = float(value)
                except ValueError as exc:
                    raise AppError("STRIPE_SIGNATURE_INVALID", "Stripe signature timestamp is invalid.", 400) from exc
            elif key == "v1":
                signatures.append(value)
        if timestamp is None or not signatures:
            raise AppError("STRIPE_SIGNATURE_INVALID", "Stripe signature is malformed.", 400)
        return timestamp, signatures
