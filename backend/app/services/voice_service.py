from pathlib import Path

import requests

from app.config import settings
from app.core.errors import AppError
from app.services.provider_clients import ProviderError, raise_for_provider_response
from app.services.provider_rate_limit_service import ProviderRateLimitService

ELEVENLABS_BASE_URL = "https://api.elevenlabs.io"


class VoiceService:
    def create_cloned_voice(self, name: str, audio_path: Path) -> str:
        if not settings.elevenlabs_api_key:
            raise AppError("ELEVENLABS_NOT_CONFIGURED", "ElevenLabs API key is not configured.", 503)

        ProviderRateLimitService().acquire("elevenlabs")
        with audio_path.open("rb") as audio_file:
            response = requests.post(
                f"{ELEVENLABS_BASE_URL}/v1/voices/add",
                headers={"xi-api-key": settings.elevenlabs_api_key},
                data={
                    "name": name,
                    "remove_background_noise": "true",
                    "description": "Voice clone created from an uploaded AI Avatar Pipeline dataset.",
                },
                files=[("files", (audio_path.name, audio_file, "application/octet-stream"))],
                timeout=settings.external_api_timeout_seconds,
            )

        raise_for_provider_response("elevenlabs", response)
        payload = response.json()
        voice_id = payload.get("voice_id")
        if not voice_id:
            raise ProviderError("elevenlabs", "ElevenLabs response did not include a voice_id.")
        return str(voice_id)

    def generate_speech_audio(self, voice_id: str, text: str) -> bytes:
        if not settings.elevenlabs_api_key:
            raise AppError("ELEVENLABS_NOT_CONFIGURED", "ElevenLabs API key is not configured.", 503)

        ProviderRateLimitService().acquire("elevenlabs")
        response = requests.post(
            f"{ELEVENLABS_BASE_URL}/v1/text-to-speech/{voice_id}",
            params={"output_format": "mp3_44100_128"},
            headers={"xi-api-key": settings.elevenlabs_api_key, "Content-Type": "application/json"},
            json={"text": text, "model_id": "eleven_multilingual_v2"},
            timeout=settings.external_api_timeout_seconds,
        )
        raise_for_provider_response("elevenlabs", response)
        return response.content
