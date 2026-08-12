import requests

from app.config import settings
from app.core.errors import AppError
from app.services.provider_clients import ProviderError, raise_for_provider_response
from app.services.provider_rate_limit_service import ProviderRateLimitService

OPENAI_RESPONSES_URL = "https://api.openai.com/v1/responses"


class LLMService:
    def generate_script_from_topic(self, topic: str, language: str = "English", template: str | None = None) -> str:
        if not settings.openai_api_key:
            raise AppError("OPENAI_NOT_CONFIGURED", "OpenAI API key is not configured.", 503)

        ProviderRateLimitService().acquire("openai")
        response = requests.post(
            OPENAI_RESPONSES_URL,
            headers={
                "Authorization": f"Bearer {settings.openai_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": settings.openai_model,
                "instructions": self._instructions(language),
                "input": (
                    "Create a clear 60-90 second presenter script about this topic. "
                    f"Language: {language}\n"
                    f"Topic: {topic}\n"
                    f"Template guidance: {template or 'Use a concise educational presenter structure.'}"
                ),
            },
            timeout=settings.external_api_timeout_seconds,
        )
        raise_for_provider_response("openai", response)
        script = self._extract_text(response.json()).strip()
        if not script:
            raise ProviderError("openai", "OpenAI response did not include script text.")
        return script

    def _extract_text(self, payload: dict) -> str:
        if isinstance(payload.get("output_text"), str):
            return payload["output_text"]

        parts: list[str] = []
        for output_item in payload.get("output", []):
            if not isinstance(output_item, dict):
                continue
            for content_item in output_item.get("content", []):
                if isinstance(content_item, dict) and content_item.get("type") == "output_text":
                    parts.append(str(content_item.get("text", "")))
        return "\n".join(part for part in parts if part)

    @staticmethod
    def _instructions(language: str) -> str:
        return (
            "Write concise, natural spoken-word scripts for AI avatar videos. "
            f"Write the final script in {language}. "
            "Return only the final script, without markdown, titles, speaker labels, or notes."
        )
