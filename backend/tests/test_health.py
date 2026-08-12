def test_health_check(client) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_metrics_endpoint_requires_token_when_configured(client, monkeypatch) -> None:
    from app.config import settings

    monkeypatch.setattr(settings, "metrics_enabled", True)
    monkeypatch.setattr(settings, "metrics_token", "metrics-secret")

    forbidden = client.get("/api/v1/metrics")
    allowed = client.get("/api/v1/metrics", headers={"Authorization": "Bearer metrics-secret"})

    assert forbidden.status_code == 403
    assert allowed.status_code == 200
    assert "ai_avatar_pipeline_uptime_seconds" in allowed.text


def test_operational_metrics_expose_events_and_readiness(client, monkeypatch) -> None:
    from app.config import settings
    from app.services.metrics_service import increment_event, reset_metrics, set_gauge

    reset_metrics()
    increment_event("job_failed", job_type="video", resource_type="video")
    increment_event("provider_throttled", provider="heygen")
    set_gauge("readiness_check", 0, check="redis")
    monkeypatch.setattr(settings, "metrics_enabled", True)
    monkeypatch.setattr(settings, "metrics_token", "metrics-secret")

    response = client.get("/api/v1/metrics", headers={"Authorization": "Bearer metrics-secret"})

    assert response.status_code == 200
    assert 'ai_avatar_pipeline_events_total{event="job_failed",job_type="video",resource_type="video"} 1' in response.text
    assert 'ai_avatar_pipeline_events_total{event="provider_throttled",provider="heygen"} 1' in response.text
    assert 'ai_avatar_pipeline_readiness_check{check="redis"} 0' in response.text


def test_metrics_endpoint_disabled_by_default(client, monkeypatch) -> None:
    from app.config import settings

    monkeypatch.setattr(settings, "metrics_enabled", False)
    monkeypatch.setattr(settings, "metrics_token", "")

    response = client.get("/api/v1/metrics")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "METRICS_DISABLED"


def test_metrics_endpoint_requires_configured_token_when_enabled(client, monkeypatch) -> None:
    from app.config import settings

    monkeypatch.setattr(settings, "metrics_enabled", True)
    monkeypatch.setattr(settings, "metrics_token", "")

    response = client.get("/api/v1/metrics")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "METRICS_TOKEN_REQUIRED"


def test_startup_checks_public_response_is_redacted(client) -> None:
    response = client.get("/api/v1/startup-checks")

    assert response.status_code in {200, 503}
    checks = response.json()["checks"]
    assert checks
    assert all("name" in check and "ok" in check for check in checks)
    assert all("message" not in check for check in checks)


def test_production_startup_checks_require_internal_and_metrics_settings(monkeypatch) -> None:
    from app.config import settings
    from app.deployment.startup_checks import check_production_settings

    required_values = {
        "app_env": "production",
        "database_url": "postgresql+psycopg2://user:pass@db:5432/app",
        "redis_url": "redis://redis:6379/0",
        "supabase_url": "https://project.supabase.co",
        "supabase_service_role_key": "service-role",
        "supabase_storage_bucket": "media",
        "openai_api_key": "openai",
        "elevenlabs_api_key": "elevenlabs",
        "heygen_api_key": "heygen",
        "stripe_secret_key": "stripe",
        "stripe_webhook_secret": "whsec_test",
        "stripe_starter_price_id": "price_starter",
        "stripe_creator_price_id": "price_creator",
        "stripe_pro_price_id": "price_pro",
        "jwt_secret_key": "jwt-secret",
        "webhook_secret_encryption_key": "webhook-secret",
        "internal_api_token": "internal-secret",
        "internal_allowed_cidrs": "10.0.0.0/8",
        "frontend_url": "https://app.example.com",
        "backend_public_url": "https://api.example.com",
        "email_delivery_enabled": True,
        "email_provider": "brevo",
        "email_from_address": "no-reply@example.com",
        "brevo_api_key": "brevo-secret",
    }
    for name, value in required_values.items():
        monkeypatch.setattr(settings, name, value)

    monkeypatch.setattr(settings, "metrics_enabled", True)
    monkeypatch.setattr(settings, "metrics_token", "")
    missing_metrics = check_production_settings()

    monkeypatch.setattr(settings, "metrics_token", "metrics-secret")
    configured = check_production_settings()

    assert missing_metrics.ok is False
    assert "METRICS_TOKEN" in missing_metrics.message
    assert configured.ok is True
