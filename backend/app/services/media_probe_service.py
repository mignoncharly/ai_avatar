import json
import math
import shutil
import subprocess
from pathlib import Path


class MediaProbeService:
    def ffprobe(self, path: Path) -> dict:
        ffprobe_path = shutil.which("ffprobe")
        if not ffprobe_path:
            raise RuntimeError("ffprobe is not installed or not available on PATH.")

        result = subprocess.run(
            [
                ffprobe_path,
                "-v",
                "error",
                "-print_format",
                "json",
                "-show_format",
                "-show_streams",
                str(path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        return json.loads(result.stdout)

    def audio_volume(self, path: Path) -> dict[str, float]:
        ffmpeg_path = shutil.which("ffmpeg")
        if not ffmpeg_path:
            raise RuntimeError("ffmpeg is not installed or not available on PATH.")

        result = subprocess.run(
            [
                ffmpeg_path,
                "-i",
                str(path),
                "-filter:a",
                "volumedetect",
                "-f",
                "null",
                "-",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        output = f"{result.stdout}\n{result.stderr}"
        metrics: dict[str, float] = {}
        for line in output.splitlines():
            if "mean_volume:" in line:
                metrics["mean_volume_db"] = self._parse_db_value(line)
            if "max_volume:" in line:
                metrics["max_volume_db"] = self._parse_db_value(line)
        return metrics

    @staticmethod
    def duration_seconds(probe: dict) -> float:
        raw_duration = probe.get("format", {}).get("duration")
        return float(raw_duration or 0)

    @staticmethod
    def video_dimensions(probe: dict) -> tuple[int, int]:
        for stream in probe.get("streams", []):
            if stream.get("codec_type") == "video":
                return int(stream.get("width", 0)), int(stream.get("height", 0))
        return 0, 0

    @staticmethod
    def _parse_db_value(line: str) -> float:
        value = line.rsplit(":", 1)[-1].strip().split(" ", 1)[0]
        try:
            return float(value)
        except ValueError:
            return math.nan
