import hashlib
import hmac
import json
import time
import uuid
from datetime import datetime, timedelta, timezone

from app.config import settings
from app.db.session import get_db
from app.models.user import User
from app.services.billing_service import CREDIT_PACKS


def signup(client, email: str, password: str = "Str0ngPass!23") -> tuple[str, str]:
    response = client.post("/api/v1/auth/signup", json={"email": email, "password": password})
    assert response.status_code == 201
    payload = response.json()
    return payload["access_token"], payload["user"]["id"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def stripe_signature(payload: bytes, secret: str) -> str:
    timestamp = int(time.time())
    signed_payload = f"{timestamp}.".encode("utf-8") + payload
    signature = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={signature}"


def test_billing_plans_and_summary(client) -> None:
    token, _ = signup(client, "owner@example.com")

    plans_response = client.get("/api/v1/billing/plans")
    summary_response = client.get("/api/v1/billing/summary", headers=auth_headers(token))

    assert plans_response.status_code == 200
    plan_codes = {plan["code"] for plan in plans_response.json()}
    assert plan_codes >= {"starter", "creator", "pro"}
    assert "enterprise" not in plan_codes
    assert summary_response.status_code == 200
    assert summary_response.json()["credits_balance"] == 0
    assert summary_response.json()["credit_transactions"] == []


def test_subscription_checkout_returns_redirect_url(client, monkeypatch) -> None:
    token, _ = signup(client, "owner@example.com")
    monkeypatch.setattr(settings, "stripe_creator_price_id", "price_creator_test")

    def fake_checkout(self, params):
        assert ("mode", "subscription") in params
        assert ("line_items[0][price]", "price_creator_test") in params
        assert ("metadata[trial_enabled]", "true") in params
        assert ("subscription_data[trial_period_days]", "7") in params
        return "https://checkout.stripe.test/session"

    monkeypatch.setattr("app.services.stripe_service.StripeService.create_checkout_session", fake_checkout)

    response = client.post(
        "/api/v1/billing/checkout/subscription",
        headers=auth_headers(token),
        json={"plan_code": "creator"},
    )

    assert response.status_code == 200
    assert response.json()["checkout_url"] == "https://checkout.stripe.test/session"


def test_existing_stripe_customer_does_not_receive_new_trial(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")
    monkeypatch.setattr(settings, "stripe_creator_price_id", "price_creator_test")
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        user = session.get(User, uuid.UUID(user_id))
        user.stripe_customer_id = "cus_existing"
        user.subscription_status = "canceled"
        session.add(user)
        session.commit()
    finally:
        db_generator.close()

    def fake_checkout(self, params):
        assert ("metadata[trial_enabled]", "false") in params
        assert ("subscription_data[trial_period_days]", "7") not in params
        return "https://checkout.stripe.test/session"

    monkeypatch.setattr("app.services.stripe_service.StripeService.create_checkout_session", fake_checkout)

    response = client.post(
        "/api/v1/billing/checkout/subscription",
        headers=auth_headers(token),
        json={"plan_code": "creator"},
    )

    assert response.status_code == 200


def test_trial_checkout_activates_trial_and_grants_credits_once(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test")
    payload = {
        "id": "evt_trial_checkout",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "id": "cs_trial",
                "customer": "cus_trial",
                "subscription": "sub_trial",
                "metadata": {
                    "purchase_type": "subscription",
                    "user_id": user_id,
                    "plan_code": "creator",
                    "trial_enabled": "true",
                },
            }
        },
    }
    raw_payload = json.dumps(payload, separators=(",", ":")).encode()
    headers = {"Stripe-Signature": stripe_signature(raw_payload, "whsec_test")}

    response = client.post("/api/v1/billing/webhook/stripe", content=raw_payload, headers=headers)
    duplicate_response = client.post("/api/v1/billing/webhook/stripe", content=raw_payload, headers=headers)
    summary = client.get("/api/v1/billing/summary", headers=auth_headers(token))

    assert response.status_code == 200
    assert duplicate_response.status_code == 200
    assert summary.json()["plan"] == "creator"
    assert summary.json()["subscription_status"] == "trialing"
    assert summary.json()["stripe_subscription_id"] == "sub_trial"
    assert summary.json()["trial_started_at"] is not None
    assert summary.json()["trial_ends_at"] is not None
    assert summary.json()["trial_used_at"] is not None
    assert summary.json()["trial_eligible"] is False
    assert summary.json()["credits_balance"] == 200
    assert len(summary.json()["credit_transactions"]) == 1


def test_user_cannot_obtain_second_trial_after_cancellation(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test")
    monkeypatch.setattr(settings, "stripe_creator_price_id", "price_creator_test")
    trial_payload = {
        "id": "evt_trial_checkout",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "id": "cs_trial",
                "customer": "cus_trial",
                "subscription": "sub_trial",
                "metadata": {
                    "purchase_type": "subscription",
                    "user_id": user_id,
                    "plan_code": "creator",
                    "trial_enabled": "true",
                },
            }
        },
    }
    raw_trial_payload = json.dumps(trial_payload, separators=(",", ":")).encode()
    client.post(
        "/api/v1/billing/webhook/stripe",
        content=raw_trial_payload,
        headers={"Stripe-Signature": stripe_signature(raw_trial_payload, "whsec_test")},
    )
    cancel_payload = {
        "id": "evt_subscription_deleted",
        "type": "customer.subscription.deleted",
        "data": {"object": {"id": "sub_trial", "customer": "cus_trial"}},
    }
    raw_cancel_payload = json.dumps(cancel_payload, separators=(",", ":")).encode()
    client.post(
        "/api/v1/billing/webhook/stripe",
        content=raw_cancel_payload,
        headers={"Stripe-Signature": stripe_signature(raw_cancel_payload, "whsec_test")},
    )

    def fake_checkout(self, params):
        assert ("metadata[trial_enabled]", "false") in params
        assert ("subscription_data[trial_period_days]", "7") not in params
        return "https://checkout.stripe.test/session"

    monkeypatch.setattr("app.services.stripe_service.StripeService.create_checkout_session", fake_checkout)
    checkout_response = client.post(
        "/api/v1/billing/checkout/subscription",
        headers=auth_headers(token),
        json={"plan_code": "creator"},
    )
    summary_response = client.get("/api/v1/billing/summary", headers=auth_headers(token))

    assert checkout_response.status_code == 200
    assert summary_response.json()["plan"] == "free"
    assert summary_response.json()["subscription_status"] == "canceled"
    assert summary_response.json()["trial_used_at"] is not None
    assert summary_response.json()["trial_eligible"] is False


def test_trial_expires_cleanly_from_billing_summary(client) -> None:
    token, user_id = signup(client, "owner@example.com")
    expired_at = datetime.now(timezone.utc) - timedelta(days=1)
    started_at = expired_at - timedelta(days=7)
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        user = session.get(User, uuid.UUID(user_id))
        user.plan = "creator"
        user.subscription_status = "trialing"
        user.stripe_customer_id = "cus_trial"
        user.stripe_subscription_id = "sub_trial"
        user.trial_started_at = started_at
        user.trial_ends_at = expired_at
        user.trial_used_at = started_at
        session.add(user)
        session.commit()
    finally:
        db_generator.close()

    summary_response = client.get("/api/v1/billing/summary", headers=auth_headers(token))

    assert summary_response.status_code == 200
    assert summary_response.json()["plan"] == "free"
    assert summary_response.json()["subscription_status"] == "trial_expired"
    assert summary_response.json()["stripe_subscription_id"] is None
    assert summary_response.json()["trial_started_at"] is None
    assert summary_response.json()["trial_ends_at"] is None
    assert summary_response.json()["trial_used_at"] is not None
    assert summary_response.json()["trial_eligible"] is False


def test_subscription_webhook_repairs_trial_entitlement_state(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test")
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        user = session.get(User, uuid.UUID(user_id))
        user.stripe_customer_id = "cus_trial"
        user.plan = "creator"
        user.subscription_status = "trialing"
        user.trial_started_at = datetime.now(timezone.utc) - timedelta(days=3)
        user.trial_ends_at = datetime.now(timezone.utc) + timedelta(days=4)
        user.trial_used_at = user.trial_started_at
        session.add(user)
        session.commit()
    finally:
        db_generator.close()
    payload = {
        "id": "evt_subscription_updated",
        "type": "customer.subscription.updated",
        "data": {
            "object": {
                "id": "sub_repaired",
                "customer": "cus_trial",
                "status": "active",
                "metadata": {"user_id": user_id, "plan_code": "creator"},
            }
        },
    }
    raw_payload = json.dumps(payload, separators=(",", ":")).encode()

    response = client.post(
        "/api/v1/billing/webhook/stripe",
        content=raw_payload,
        headers={"Stripe-Signature": stripe_signature(raw_payload, "whsec_test")},
    )
    summary_response = client.get("/api/v1/billing/summary", headers=auth_headers(token))

    assert response.status_code == 200
    assert summary_response.json()["plan"] == "creator"
    assert summary_response.json()["subscription_status"] == "active"
    assert summary_response.json()["stripe_subscription_id"] == "sub_repaired"
    assert summary_response.json()["trial_started_at"] is None
    assert summary_response.json()["trial_ends_at"] is None
    assert summary_response.json()["trial_used_at"] is not None


def test_webhook_rejects_invalid_signature(client, monkeypatch) -> None:
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test")
    payload = json.dumps({"id": "evt_invalid", "type": "checkout.session.completed", "data": {"object": {}}}).encode()

    response = client.post(
        "/api/v1/billing/webhook/stripe",
        content=payload,
        headers={"Stripe-Signature": "t=1,v1=bad"},
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "STRIPE_SIGNATURE_INVALID"


def test_credit_pack_webhook_increments_balance_once(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test")
    pack = CREDIT_PACKS["boost_25"]
    payload = {
        "id": "evt_credit_pack",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "id": "cs_test_credit",
                "customer": "cus_test",
                "payment_intent": "pi_credit_pack",
                "payment_status": "paid",
                "metadata": {
                    "purchase_type": "credits",
                    "user_id": user_id,
                    "credit_pack_code": pack.code,
                    "credits": str(pack.credits),
                },
            }
        },
    }
    raw_payload = json.dumps(payload, separators=(",", ":")).encode()
    headers = {"Stripe-Signature": stripe_signature(raw_payload, "whsec_test")}

    response = client.post("/api/v1/billing/webhook/stripe", content=raw_payload, headers=headers)
    duplicate_response = client.post("/api/v1/billing/webhook/stripe", content=raw_payload, headers=headers)

    assert response.status_code == 200
    assert response.json() == {"received": True, "duplicate": False}
    assert duplicate_response.status_code == 200
    assert duplicate_response.json() == {"received": True, "duplicate": True}

    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        user = session.get(User, uuid.UUID(user_id))
        assert user.credits_balance == pack.credits
    finally:
        db_generator.close()

    summary = client.get("/api/v1/billing/summary", headers=auth_headers(token))
    assert summary.status_code == 200
    assert len(summary.json()["credit_transactions"]) == 1


def test_subscription_cancellation_updates_user(client, monkeypatch) -> None:
    token, user_id = signup(client, "owner@example.com")
    monkeypatch.setattr(settings, "stripe_webhook_secret", "whsec_test")
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        user = session.get(User, uuid.UUID(user_id))
        user.plan = "creator"
        user.subscription_status = "active"
        user.stripe_customer_id = "cus_cancel"
        session.add(user)
        session.commit()
    finally:
        db_generator.close()

    payload = {
        "id": "evt_subscription_deleted",
        "type": "customer.subscription.deleted",
        "data": {"object": {"id": "sub_test", "customer": "cus_cancel"}},
    }
    raw_payload = json.dumps(payload, separators=(",", ":")).encode()

    response = client.post(
        "/api/v1/billing/webhook/stripe",
        content=raw_payload,
        headers={"Stripe-Signature": stripe_signature(raw_payload, "whsec_test")},
    )
    summary_response = client.get("/api/v1/billing/summary", headers=auth_headers(token))

    assert response.status_code == 200
    assert summary_response.json()["plan"] == "free"
    assert summary_response.json()["subscription_status"] == "canceled"
