import tempfile
import uuid
import logging
from pathlib import Path

from sqlalchemy.orm import Session

from app.models.dataset import Dataset
from app.repositories.dataset_repository import DatasetRepository
from app.services.media_probe_service import MediaProbeService
from app.services.safe_errors import log_external_exception
from app.services.storage_service import StorageService

DATASET_REJECTION_MESSAGE = "Your dataset does not meet the required criteria."
VALIDATION_ERROR_DETAILS = "Validation could not inspect this file."
logger = logging.getLogger(__name__)


class DatasetValidationService:
    def __init__(
        self,
        db: Session,
        storage: StorageService | None = None,
        media_probe: MediaProbeService | None = None,
    ) -> None:
        self.db = db
        self.datasets = DatasetRepository(db)
        self.storage = storage or StorageService()
        self.media_probe = media_probe or MediaProbeService()

    def validate_by_id(self, dataset_id: uuid.UUID) -> Dataset:
        dataset = self.datasets.get_by_id(dataset_id)
        if dataset is None:
            raise ValueError(f"Dataset {dataset_id} was not found.")

        self.datasets.update_validation(dataset, "validating", None)

        try:
            report = self._validate_dataset_files(dataset)
            status = "valid" if report["passed"] else "invalid"
            if not report["passed"]:
                report["message"] = DATASET_REJECTION_MESSAGE
            return self.datasets.update_validation(dataset, status, report)
        except Exception as exc:
            log_external_exception(logger, "dataset validation failed", exc, dataset_id=str(dataset.id))
            report = {
                "passed": False,
                "message": DATASET_REJECTION_MESSAGE,
                "checks": [
                    {
                        "code": "DATASET_VALIDATION_FAILED",
                        "passed": False,
                        "details": VALIDATION_ERROR_DETAILS,
                    }
                ],
            }
            return self.datasets.update_validation(dataset, "failed", report)

    def _validate_dataset_files(self, dataset: Dataset) -> dict:
        video_suffix = Path(dataset.video_storage_key).suffix or ".mp4"
        audio_suffix = Path(dataset.audio_storage_key).suffix or ".wav"

        with tempfile.TemporaryDirectory() as temp_dir:
            video_path = self.storage.download_to_temp_file(dataset.video_storage_key, video_suffix)
            audio_path = self.storage.download_to_temp_file(dataset.audio_storage_key, audio_suffix)
            try:
                video_checks = self.validate_video_file(video_path)
                audio_checks = self.validate_audio_file(audio_path)
            finally:
                video_path.unlink(missing_ok=True)
                audio_path.unlink(missing_ok=True)

        checks = video_checks + audio_checks
        return {"passed": all(check["passed"] for check in checks), "checks": checks}

    def validate_video_file(self, path: Path) -> list[dict]:
        checks: list[dict] = []
        try:
            probe = self.media_probe.ffprobe(path)
            duration = self.media_probe.duration_seconds(probe)
            width, height = self.media_probe.video_dimensions(probe)
            checks.append(
                {
                    "code": "VIDEO_RESOLUTION_MIN_1080P",
                    "passed": width >= 1920 and height >= 1080,
                    "details": {"width": width, "height": height},
                }
            )
            checks.append(
                {
                    "code": "VIDEO_DURATION_RECOMMENDED_20_TO_40_MINUTES",
                    "passed": 20 * 60 <= duration <= 40 * 60,
                    "details": {"duration_seconds": duration},
                }
            )
        except Exception as exc:
            log_external_exception(logger, "video probe failed", exc)
            checks.append({"code": "VIDEO_PROBE_AVAILABLE", "passed": False, "details": VALIDATION_ERROR_DETAILS})
            return checks

        checks.extend(self._opencv_video_checks(path))
        return checks

    def validate_audio_file(self, path: Path) -> list[dict]:
        checks: list[dict] = []
        try:
            probe = self.media_probe.ffprobe(path)
            duration = self.media_probe.duration_seconds(probe)
            volume = self.media_probe.audio_volume(path)
            mean_volume = volume.get("mean_volume_db")
            max_volume = volume.get("max_volume_db")

            checks.append(
                {
                    "code": "AUDIO_DURATION_10_TO_30_MINUTES",
                    "passed": 10 * 60 <= duration <= 30 * 60,
                    "details": {"duration_seconds": duration},
                }
            )
            checks.append(
                {
                    "code": "AUDIO_LEVEL_AUDIBLE",
                    "passed": mean_volume is not None and mean_volume > -35,
                    "details": {"mean_volume_db": mean_volume},
                }
            )
            checks.append(
                {
                    "code": "AUDIO_NOT_CLIPPING",
                    "passed": max_volume is not None and max_volume < -0.1,
                    "details": {"max_volume_db": max_volume},
                }
            )
        except Exception as exc:
            log_external_exception(logger, "audio probe failed", exc)
            checks.append({"code": "AUDIO_PROBE_AVAILABLE", "passed": False, "details": VALIDATION_ERROR_DETAILS})
        return checks

    @staticmethod
    def _opencv_video_checks(path: Path) -> list[dict]:
        try:
            import cv2
        except Exception as exc:
            log_external_exception(logger, "opencv import failed", exc)
            return [{"code": "OPENCV_AVAILABLE", "passed": False, "details": VALIDATION_ERROR_DETAILS}]

        capture = cv2.VideoCapture(str(path))
        if not capture.isOpened():
            return [{"code": "VIDEO_READABLE_BY_OPENCV", "passed": False}]

        frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        sample_count = min(20, max(1, frame_count))
        step = max(1, frame_count // sample_count) if frame_count else 1
        cascade = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")

        faces_detected = 0
        brightness_values: list[float] = []
        noise_values: list[float] = []

        for index in range(sample_count):
            capture.set(cv2.CAP_PROP_POS_FRAMES, index * step)
            ok, frame = capture.read()
            if not ok:
                continue
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5, minSize=(80, 80))
            if len(faces) > 0:
                faces_detected += 1
            brightness_values.append(float(gray.mean()))
            noise_values.append(float(gray.std()))

        capture.release()

        analyzed = max(1, len(brightness_values))
        face_ratio = faces_detected / analyzed
        avg_brightness = sum(brightness_values) / analyzed if brightness_values else 0
        avg_noise = sum(noise_values) / analyzed if noise_values else 0

        return [
            {
                "code": "FACE_DETECTED_IN_SAMPLED_FRAMES",
                "passed": face_ratio >= 0.6,
                "details": {"face_detection_ratio": face_ratio},
            },
            {
                "code": "VIDEO_LIGHTING_ACCEPTABLE",
                "passed": 70 <= avg_brightness <= 210,
                "details": {"average_brightness": avg_brightness},
            },
            {
                "code": "VIDEO_VISUAL_NOISE_ACCEPTABLE",
                "passed": avg_noise < 85,
                "details": {"average_frame_stddev": avg_noise},
            },
        ]
