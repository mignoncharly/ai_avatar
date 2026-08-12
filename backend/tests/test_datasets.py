from unittest.mock import ANY, Mock


def signup(client, email: str, password: str = "Str0ngPass!23") -> str:
    response = client.post("/api/v1/auth/signup", json={"email": email, "password": password})
    assert response.status_code == 201
    return response.json()["access_token"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def create_dataset(client, token: str):
    return client.post(
        "/api/v1/datasets",
        headers=auth_headers(token),
        json={"video_filename": "dataset-video.mp4", "audio_filename": "dataset-audio.wav"},
    )


def test_create_and_list_datasets_for_current_user(client) -> None:
    token = signup(client, "owner@example.com")

    create_response = create_dataset(client, token)
    list_response = client.get("/api/v1/datasets", headers=auth_headers(token))

    assert create_response.status_code == 201
    dataset = create_response.json()
    assert dataset["validation_status"] == "pending"
    assert dataset["video_storage_key"].endswith("/video/original.mp4")
    assert dataset["audio_storage_key"].endswith("/audio/original.wav")
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1


def test_dataset_access_is_user_isolated(client) -> None:
    owner_token = signup(client, "owner@example.com")
    other_token = signup(client, "other@example.com")
    dataset_id = create_dataset(client, owner_token).json()["id"]

    response = client.get(f"/api/v1/datasets/{dataset_id}", headers=auth_headers(other_token))

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "RESOURCE_FORBIDDEN"


def test_upload_url_rejects_invalid_content_type_before_storage_check(client) -> None:
    token = signup(client, "owner@example.com")
    dataset_id = create_dataset(client, token).json()["id"]

    response = client.post(
        f"/api/v1/datasets/{dataset_id}/upload-url",
        headers=auth_headers(token),
        json={"file_type": "video", "content_type": "text/plain", "size_bytes": 100},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_VIDEO_TYPE"


def test_upload_url_requires_supabase_for_valid_upload_metadata(client, monkeypatch) -> None:
    monkeypatch.setattr("app.config.settings.supabase_storage_bucket", "")
    token = signup(client, "owner@example.com")
    dataset_id = create_dataset(client, token).json()["id"]

    response = client.post(
        f"/api/v1/datasets/{dataset_id}/upload-url",
        headers=auth_headers(token),
        json={"file_type": "video", "content_type": "video/mp4", "size_bytes": 100},
    )

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SUPABASE_STORAGE_NOT_CONFIGURED"


def test_signed_upload_url_uploads_to_supabase_storage(client, monkeypatch) -> None:
    monkeypatch.setattr("app.config.settings.supabase_url", "https://project.supabase.co")
    monkeypatch.setattr("app.config.settings.supabase_service_role_key", "service-role")
    monkeypatch.setattr("app.config.settings.supabase_storage_bucket", "media")

    class FakeStorageResponse:
        ok = True
        status_code = 200
        text = ""

        def json(self):
            return {
                "signedURL": "/object/upload/sign/media/user/owner/datasets/video/original.mp4?token=signed-token",
            }

    post_mock = Mock(return_value=FakeStorageResponse())
    monkeypatch.setattr("app.services.storage_service.requests.post", post_mock)

    token = signup(client, "owner@example.com")
    dataset_id = create_dataset(client, token).json()["id"]
    signed_response = client.post(
        f"/api/v1/datasets/{dataset_id}/upload-url",
        headers=auth_headers(token),
        json={"file_type": "video", "content_type": "video/mp4", "size_bytes": 5},
    )

    assert signed_response.status_code == 200
    payload = signed_response.json()
    assert payload["storage_key"].endswith("/video/original.mp4")
    assert payload["upload_url"] == (
        "https://project.supabase.co/storage/v1/object/upload/sign/media/user/owner/datasets/video/original.mp4"
        "?token=signed-token"
    )
    post_mock.assert_called_once()
    assert post_mock.call_args.args[0].startswith("https://project.supabase.co/storage/v1/object/upload/sign/media/user/")
    assert post_mock.call_args.kwargs["headers"]["x-upsert"] == "true"


def test_storage_errors_do_not_expose_supabase_payloads(client, monkeypatch) -> None:
    monkeypatch.setattr("app.config.settings.supabase_url", "https://project.supabase.co")
    monkeypatch.setattr("app.config.settings.supabase_service_role_key", "service-role-secret")
    monkeypatch.setattr("app.config.settings.supabase_storage_bucket", "private-media")

    class FakeStorageResponse:
        ok = False
        status_code = 500
        text = "service-role-secret private-media signed-token"
        url = "https://project.supabase.co/storage/v1/object/upload/sign/private-media/user/owner?token=signed-token"

        def json(self):
            return {"message": "service-role-secret private-media signed-token"}

    monkeypatch.setattr("app.services.storage_service.requests.post", Mock(return_value=FakeStorageResponse()))
    token = signup(client, "owner@example.com")
    dataset_id = create_dataset(client, token).json()["id"]

    response = client.post(
        f"/api/v1/datasets/{dataset_id}/upload-url",
        headers=auth_headers(token),
        json={"file_type": "video", "content_type": "video/mp4", "size_bytes": 5},
    )

    body = response.text
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "SUPABASE_STORAGE_ERROR"
    assert "service-role-secret" not in body
    assert "private-media" not in body
    assert "signed-token" not in body


def test_complete_upload_queues_validation(client, monkeypatch) -> None:
    token = signup(client, "owner@example.com")
    dataset_id = create_dataset(client, token).json()["id"]
    delay_mock = Mock()
    verify_mock = Mock()
    monkeypatch.setattr("app.api.routes.datasets.validate_dataset_task.delay", delay_mock)
    monkeypatch.setattr("app.api.routes.datasets.StorageService.verify_object_exists", verify_mock)

    response = client.post(
        f"/api/v1/datasets/{dataset_id}/complete-upload",
        headers=auth_headers(token),
    )

    assert response.status_code == 200
    assert response.json()["queued"] is True
    assert response.json()["dataset"]["validation_status"] == "queued"
    delay_mock.assert_called_once_with(dataset_id, ANY)
    assert verify_mock.call_count == 2
