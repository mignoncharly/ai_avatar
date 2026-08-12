from __future__ import annotations

import sys
import uuid
from pathlib import Path

import requests
from dotenv import dotenv_values


ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT / "backend" / ".env"
TIMEOUT = 20


def main() -> int:
    env = dotenv_values(ENV_PATH)
    results: list[tuple[str, bool, str]] = []

    results.append(check_openai(env))
    results.append(check_elevenlabs(env))
    results.append(check_heygen(env))
    results.extend(check_supabase_storage(env))

    for name, ok, message in results:
        status = "OK" if ok else "FAIL"
        print(f"{status} {name}: {message}")

    return 0 if all(ok for _, ok, _ in results) else 1


def check_openai(env: dict[str, str | None]) -> tuple[str, bool, str]:
    key = env.get("OPENAI_API_KEY")
    model = env.get("OPENAI_MODEL") or "not configured"
    if not key:
        return ("OpenAI", False, "OPENAI_API_KEY is empty")

    try:
        response = requests.get(
            "https://api.openai.com/v1/models",
            headers={"Authorization": f"Bearer {key}"},
            timeout=TIMEOUT,
        )
        if response.status_code != 200:
            return ("OpenAI", False, f"models endpoint returned HTTP {response.status_code}: {safe_error(response)}")

        payload = response.json()
        model_ids = {item.get("id") for item in payload.get("data", []) if isinstance(item, dict)}
        if model in model_ids:
            return ("OpenAI", True, f"API key is valid and configured model is available: {model}")
        return ("OpenAI", True, f"API key is valid, but configured model was not listed: {model}")
    except Exception as exc:
        return ("OpenAI", False, str(exc))


def check_elevenlabs(env: dict[str, str | None]) -> tuple[str, bool, str]:
    key = env.get("ELEVENLABS_API_KEY")
    if not key:
        return ("ElevenLabs", False, "ELEVENLABS_API_KEY is empty")

    try:
        voices = requests.get("https://api.elevenlabs.io/v1/voices", headers={"xi-api-key": key}, timeout=TIMEOUT)
        models = requests.get("https://api.elevenlabs.io/v1/models", headers={"xi-api-key": key}, timeout=TIMEOUT)
        if voices.status_code == 200 and models.status_code == 200:
            return ("ElevenLabs", True, "API key is valid; voices and models endpoints are reachable")
        if voices.status_code == 200:
            return (
                "ElevenLabs",
                True,
                "API key is valid and voices endpoint is reachable; optional models/user read permissions are not enabled",
            )

        subscription = requests.get(
            "https://api.elevenlabs.io/v1/user/subscription",
            headers={"xi-api-key": key},
            timeout=TIMEOUT,
        )
        messages = [
            f"voices HTTP {voices.status_code}: {safe_error(voices)}",
            f"models HTTP {models.status_code}: {safe_error(models)}",
            f"subscription HTTP {subscription.status_code}: {safe_error(subscription)}",
        ]
        return ("ElevenLabs", False, "; ".join(messages))
    except Exception as exc:
        return ("ElevenLabs", False, str(exc))


def check_heygen(env: dict[str, str | None]) -> tuple[str, bool, str]:
    key = env.get("HEYGEN_API_KEY")
    if not key:
        return ("HeyGen", False, "HEYGEN_API_KEY is empty")

    endpoints = [
        "https://api.heygen.com/v2/user/remaining_quota",
        "https://api.heygen.com/v1/user/remaining_quota",
    ]
    last_message = ""
    for endpoint in endpoints:
        try:
            response = requests.get(endpoint, headers={"x-api-key": key}, timeout=TIMEOUT)
            if response.status_code == 200:
                return ("HeyGen", True, f"API key is valid; quota endpoint reachable ({endpoint.rsplit('/', 1)[0]})")
            last_message = f"{endpoint} returned HTTP {response.status_code}: {safe_error(response)}"
            if response.status_code in {401, 403}:
                return ("HeyGen", False, last_message)
        except Exception as exc:
            last_message = str(exc)
    return ("HeyGen", False, last_message or "quota endpoint was not reachable")


def check_supabase_storage(env: dict[str, str | None]) -> list[tuple[str, bool, str]]:
    supabase_url = (env.get("SUPABASE_URL") or "").rstrip("/")
    service_role_key = env.get("SUPABASE_SERVICE_ROLE_KEY")
    bucket = env.get("SUPABASE_STORAGE_BUCKET")
    if not supabase_url or not service_role_key or not bucket:
        return [("Supabase Storage", False, "SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, or SUPABASE_STORAGE_BUCKET is empty")]

    headers = {
        "apikey": service_role_key,
        "Authorization": f"Bearer {service_role_key}",
    }
    storage_base = f"{supabase_url}/storage/v1"
    results: list[tuple[str, bool, str]] = []

    try:
        response = requests.get(f"{storage_base}/bucket/{bucket}", headers=headers, timeout=TIMEOUT)
        if response.status_code == 200:
            results.append(("Supabase bucket", True, "bucket is reachable with the service-role key"))
        else:
            results.append(("Supabase bucket", False, f"HTTP {response.status_code}: {safe_error(response)}"))
            return results
    except Exception as exc:
        results.append(("Supabase bucket", False, str(exc)))
        return results

    key = f"local-storage-check/{uuid.uuid4()}.mp4"
    try:
        upload_response = requests.put(
            f"{storage_base}/object/{bucket}/{key}",
            headers={**headers, "Content-Type": "video/mp4", "x-upsert": "true"},
            data=b"local-storage-check",
            timeout=TIMEOUT,
        )
        if upload_response.status_code in {200, 201}:
            results.append(("Supabase upload", True, "service-role upload works"))
        else:
            results.append(("Supabase upload", False, f"HTTP {upload_response.status_code}: {safe_error(upload_response)}"))
            return results
    except Exception as exc:
        results.append(("Supabase upload", False, str(exc)))
        return results

    try:
        sign_response = requests.post(
            f"{storage_base}/object/sign/{bucket}/{key}",
            headers=headers,
            json={"expiresIn": 300},
            timeout=TIMEOUT,
        )
        payload = sign_response.json() if sign_response.headers.get("content-type", "").startswith("application/json") else {}
        signed_url = payload.get("signedURL") or payload.get("signedUrl")
        if sign_response.status_code == 200 and signed_url:
            results.append(("Supabase signed download", True, "signed download URL creation works"))
        else:
            results.append(("Supabase signed download", False, f"HTTP {sign_response.status_code}: {safe_error(sign_response)}"))
    except Exception as exc:
        results.append(("Supabase signed download", False, str(exc)))

    return results


def safe_error(response: requests.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        return response.text[:250]
    if isinstance(payload, dict):
        error = payload.get("error") or payload.get("detail") or payload.get("message") or payload
        return str(error)[:300]
    return str(payload)[:300]


if __name__ == "__main__":
    sys.exit(main())
