def signup(client, email: str = "user@example.com", password: str = "Str0ngPass!23"):
    return client.post("/api/v1/auth/signup", json={"email": email, "password": password})


def test_signup_creates_user_and_returns_token(client) -> None:
    response = signup(client)

    assert response.status_code == 201
    payload = response.json()
    assert payload["access_token"]
    assert payload["token_type"] == "bearer"
    assert payload["user"]["email"] == "user@example.com"
    assert "password_hash" not in payload["user"]
    assert client.cookies.get("ai_avatar_access")
    assert client.cookies.get("ai_avatar_refresh")
    assert client.cookies.get("ai_avatar_csrf")


def test_signup_rejects_duplicate_email(client) -> None:
    assert signup(client).status_code == 201

    response = signup(client)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EMAIL_ALREADY_REGISTERED"


def test_signup_rejects_weak_and_common_passwords(client) -> None:
    common_response = signup(client, email="common@example.com", password="password123")
    simple_response = signup(client, email="simple@example.com", password="longpassword")

    assert common_response.status_code == 422
    assert common_response.json()["error"]["code"] == "WEAK_PASSWORD"
    assert simple_response.status_code == 422
    assert simple_response.json()["error"]["code"] == "WEAK_PASSWORD"


def test_login_returns_token_for_valid_credentials(client) -> None:
    assert signup(client).status_code == 201

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "Str0ngPass!23"},
    )

    assert response.status_code == 200
    assert response.json()["access_token"]
    assert client.cookies.get("ai_avatar_access")
    assert client.cookies.get("ai_avatar_refresh")
    assert client.cookies.get("ai_avatar_csrf")


def test_login_rejects_invalid_credentials(client) -> None:
    assert signup(client).status_code == 201

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"


def test_api_errors_use_accept_language(client) -> None:
    assert signup(client).status_code == 201

    response = client.post(
        "/api/v1/auth/login",
        headers={"Accept-Language": "de"},
        json={"email": "user@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Ungültige E-Mail-Adresse oder ungültiges Passwort."


def test_repeated_failed_login_attempts_lock_account(client) -> None:
    assert signup(client).status_code == 201

    responses = [
        client.post(
            "/api/v1/auth/login",
            json={"email": "user@example.com", "password": "wrong-password"},
        )
        for _ in range(5)
    ]
    locked_response = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "Str0ngPass!23"},
    )

    assert [response.status_code for response in responses[:4]] == [401, 401, 401, 401]
    assert responses[4].status_code == 423
    assert responses[4].json()["error"]["code"] == "ACCOUNT_LOCKED"
    assert locked_response.status_code == 423
    assert locked_response.json()["error"]["code"] == "ACCOUNT_LOCKED"


def test_password_reset_token_is_single_use(client) -> None:
    assert signup(client).status_code == 201
    client.cookies.clear()

    request_response = client.post(
        "/api/v1/auth/password-reset/request",
        json={"email": "user@example.com"},
    )
    token = request_response.json()["reset_token"]
    reset_response = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": token, "new_password": "N3wStrong!Pass"},
    )
    replay_response = client.post(
        "/api/v1/auth/password-reset/confirm",
        json={"token": token, "new_password": "AnotherStrong!23"},
    )
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "N3wStrong!Pass"},
    )

    assert request_response.status_code == 202
    assert token
    assert reset_response.status_code == 200
    assert replay_response.status_code == 400
    assert replay_response.json()["error"]["code"] == "INVALID_PASSWORD_RESET_TOKEN"
    assert login_response.status_code == 200


def test_email_verification_token_is_single_use(client) -> None:
    assert signup(client).status_code == 201

    request_response = client.post(
        "/api/v1/auth/email-verification/request",
        headers={"X-CSRF-Token": client.cookies.get("ai_avatar_csrf")},
    )
    token = request_response.json()["verification_token"]
    confirm_response = client.post("/api/v1/auth/email-verification/confirm", json={"token": token})
    replay_response = client.post("/api/v1/auth/email-verification/confirm", json={"token": token})

    assert request_response.status_code == 202
    assert token
    assert confirm_response.status_code == 200
    assert confirm_response.json()["email_verified_at"] is not None
    assert replay_response.status_code == 400
    assert replay_response.json()["error"]["code"] == "INVALID_EMAIL_VERIFICATION_TOKEN"


def test_auth_email_flows_dispatch_transactional_emails(client, monkeypatch) -> None:
    sent: list[tuple[str, str, str | None]] = []

    class FakeEmailService:
        def send_email_verification(self, to_email: str, token: str | None, locale: str = "en") -> None:
            sent.append(("email_verification", to_email, token))

        def send_password_reset(self, to_email: str, token: str | None, locale: str = "en") -> None:
            sent.append(("password_reset", to_email, token))

    monkeypatch.setattr("app.api.routes.auth.EmailService", FakeEmailService)

    signup_response = signup(client)
    reset_response = client.post("/api/v1/auth/password-reset/request", json={"email": "user@example.com"})
    verification_response = client.post(
        "/api/v1/auth/email-verification/request",
        headers={"X-CSRF-Token": client.cookies.get("ai_avatar_csrf")},
    )

    assert signup_response.status_code == 201
    assert reset_response.status_code == 202
    assert verification_response.status_code == 202
    assert [message[0] for message in sent] == ["email_verification", "password_reset", "email_verification"]
    assert all(message[1] == "user@example.com" for message in sent)
    assert all(message[2] for message in sent)


def test_protected_routes_require_authentication(client) -> None:
    response = client.get("/api/v1/users/me")

    assert response.status_code == 401


def test_me_and_dashboard_summary_use_authenticated_user(client) -> None:
    signup_response = signup(client)
    token = signup_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me_response = client.get("/api/v1/users/me", headers=headers)
    dashboard_response = client.get("/api/v1/dashboard/summary", headers=headers)

    assert me_response.status_code == 200
    assert me_response.json()["email"] == "user@example.com"
    assert dashboard_response.status_code == 200
    assert dashboard_response.json() == {
        "plan": "free",
        "credits_balance": 0,
        "avatar_count": 0,
        "video_count": 0,
        "recent_jobs": [],
        "subscription_status": "inactive",
    }


def test_cookie_session_authenticates_browser_without_bearer_header(client) -> None:
    assert signup(client).status_code == 201

    response = client.get("/api/v1/auth/session")

    assert response.status_code == 200
    assert response.json()["email"] == "user@example.com"


def test_cookie_authenticated_unsafe_methods_require_csrf(client) -> None:
    assert signup(client).status_code == 201

    blocked = client.post(
        "/api/v1/datasets",
        json={"video_filename": "dataset-video.mp4", "audio_filename": "dataset-audio.wav"},
    )
    allowed = client.post(
        "/api/v1/datasets",
        headers={"X-CSRF-Token": client.cookies.get("ai_avatar_csrf")},
        json={"video_filename": "dataset-video.mp4", "audio_filename": "dataset-audio.wav"},
    )

    assert blocked.status_code == 403
    assert blocked.json()["error"]["code"] == "CSRF_TOKEN_MISSING"
    assert allowed.status_code == 201


def test_refresh_rotates_session_and_rejects_old_refresh_token(client) -> None:
    assert signup(client).status_code == 201
    old_refresh_token = client.cookies.get("ai_avatar_refresh")

    refresh_response = client.post("/api/v1/auth/refresh")
    new_refresh_token = client.cookies.get("ai_avatar_refresh")

    assert refresh_response.status_code == 200
    assert new_refresh_token
    assert new_refresh_token != old_refresh_token

    client.cookies.clear()
    client.cookies.set("ai_avatar_refresh", old_refresh_token)
    replay_response = client.post("/api/v1/auth/refresh")

    assert replay_response.status_code == 401
    assert replay_response.json()["error"]["code"] == "INVALID_REFRESH_TOKEN"


def test_logout_revokes_cookie_session(client) -> None:
    assert signup(client).status_code == 201
    csrf_token = client.cookies.get("ai_avatar_csrf")

    logout_response = client.post("/api/v1/auth/logout", headers={"X-CSRF-Token": csrf_token})
    session_response = client.get("/api/v1/auth/session")

    assert logout_response.status_code == 200
    assert session_response.status_code == 401
