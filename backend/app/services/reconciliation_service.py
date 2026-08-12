from sqlalchemy.orm import Session

from app.models.job import Job
from app.repositories.avatar_repository import AvatarRepository
from app.repositories.job_repository import JobRepository
from app.repositories.video_repository import VideoRepository
from app.services.video_service import VideoService


class ReconciliationService:
    def __init__(self, db: Session, video_service: VideoService | None = None) -> None:
        self.db = db
        self.jobs = JobRepository(db)
        self.avatars = AvatarRepository(db)
        self.videos = VideoRepository(db)
        self.video_service = video_service or VideoService()

    def reconcile_stuck_jobs(self, older_than_minutes: int = 60) -> list[Job]:
        reconciled: list[Job] = []
        for job in self.jobs.list_stuck(older_than_minutes=older_than_minutes):
            result = {"previous_status": job.status, "progress_step": job.progress_step}
            self.jobs.mark_failed(job, "Job was reconciled as stuck and marked failed.", result)
            if job.resource_type == "video" and job.resource_id:
                video = self.videos.get_by_id(job.resource_id)
                if video and video.status == "processing":
                    self.videos.mark_failed(video, "Video job was reconciled as stuck.")
            elif job.resource_type == "avatar" and job.resource_id:
                avatar = self.avatars.get_by_id(job.resource_id)
                if avatar and avatar.status == "processing":
                    self.avatars.mark_failed(avatar, "Avatar job was reconciled as stuck.")
            reconciled.append(job)
        return reconciled

    def reconcile_provider_videos(self) -> int:
        reconciled = 0
        for video in self.videos.list_for_user_with_provider_status(status="processing"):
            if not video.heygen_video_id:
                continue
            result = self.video_service.get_avatar_video_status(video.heygen_video_id)
            if result["status"] == "failed":
                self.videos.mark_failed(video, result["error"] or "HeyGen video generation failed.")
                reconciled += 1
        return reconciled

    def cleanup_orphaned_uploads(self) -> int:
        return 0
