import uuid

from app.config import settings
from app.db.session import get_db
from app.middleware.rate_limit import reset_memory_rate_limits
from app.models.audit_log import AuditLog
from app.models.user import User


def signup(client, email: str, password: str = "Str0ngPass!23") -> tuple[str, str]:
    response = client.post("/api/v1/auth/signup", json={"email": email, "password": password})
    assert response.status_code == 201
    payload = response.json()
    return payload["access_token"], payload["user"]["id"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_protected_routes_require_valid_token(client) -> None:
    response = client.get("/api/v1/security/session")

    assert response.status_code == 401
    assert "request_id" in response.json()["error"]


def test_security_headers_and_request_id_are_present(client) -> None:
    response = client.get("/api/v1/health", headers={"X-Request-ID": "test-request-id"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "test-request-id"
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Permissions-Policy"] == "camera=(), microphone=(), geolocation=()"
    assert "Content-Security-Policy-Report-Only" in response.headers
    csp = response.headers["Content-Security-Policy-Report-Only"]
    assert "default-src 'none'" in csp
    assert "frame-ancestors 'none'" in csp
    assert "report-uri /api/v1/security/csp-report" in csp


def test_csp_report_endpoint_collects_reports_without_auth(client) -> None:
    response = client.post(
        "/api/v1/security/csp-report",
        json={"csp-report": {"blocked-uri": "https://example.com/script.js", "violated-directive": "script-src"}},
    )

    assert response.status_code == 204
    assert response.content == b""


def test_csp_report_endpoint_limits_payload_size(client, monkeypatch) -> None:
    monkeypatch.setattr(settings, "csp_report_max_bytes", 8)

    response = client.post("/api/v1/security/csp-report", content=b"x" * 9)

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "CSP_REPORT_TOO_LARGE"


def test_security_session_exposes_plan_and_rate_limit(client) -> None:
    token, _ = signup(client, "owner@example.com")

    response = client.get("/api/v1/security/session", headers=auth_headers(token))

    assert response.status_code == 200
    assert response.json()["auth_mode"] == "bearer_token"
    assert response.json()["rate_limit_rps"] == settings.free_rate_limit_rps


def test_plan_rate_limit_returns_429(client) -> None:
    reset_memory_rate_limits(skip_redis_seconds=5)
    token, user_id = signup(client, "owner@example.com")
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        user = session.get(User, uuid.UUID(user_id))
        user.plan = "starter"
        session.add(user)
        session.commit()
    finally:
        db_generator.close()

    first_response = client.get("/api/v1/security/session", headers=auth_headers(token))
    second_response = client.get("/api/v1/security/session", headers=auth_headers(token))

    assert first_response.status_code == 200
    assert second_response.status_code == 429
    assert second_response.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"


def test_auth_endpoints_are_rate_limited_by_ip(client, monkeypatch) -> None:
    reset_memory_rate_limits(skip_redis_seconds=5)
    monkeypatch.setattr(settings, "auth_rate_limit_rps", 1)

    first_response = client.post(
        "/api/v1/auth/signup",
        json={"email": "first@example.com", "password": "Str0ngPass!23"},
    )
    second_response = client.post(
        "/api/v1/auth/signup",
        json={"email": "second@example.com", "password": "Str0ngPass!23"},
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 429
    assert second_response.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"


def test_auth_actions_are_audit_logged(client) -> None:
    _, user_id = signup(client, "owner@example.com")
    db_override = client.app.dependency_overrides[get_db]
    db_generator = db_override()
    session = next(db_generator)
    try:
        audit_logs = session.query(AuditLog).filter(AuditLog.user_id == uuid.UUID(user_id)).all()
        assert [log.action for log in audit_logs] == ["auth.signup"]
    finally:
        db_generator.close()
