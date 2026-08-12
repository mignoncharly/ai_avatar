from typing import Protocol


class ScriptGenerator(Protocol):
    def generate_script_from_topic(self, topic: str) -> str:
        ...


class VoiceProvider(Protocol):
    def generate_speech_audio(self, voice_id: str, text: str) -> bytes:
        ...


class AvatarVideoProvider(Protocol):
    def create_avatar_video(self, avatar_id: str, audio_url: str, title: str) -> str:
        ...

    def get_avatar_video_status(self, heygen_video_id: str) -> dict[str, str | None]:
        ...
