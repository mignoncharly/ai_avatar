from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.avatar import Avatar
from app.models.user import User
from app.models.video import Video
from app.repositories.job_repository import JobRepository
from app.schemas.dashboard import DashboardSummary

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardSummary:
    avatar_count = db.execute(
        select(func.count()).select_from(Avatar).where(Avatar.user_id == current_user.id)
    ).scalar_one()
    video_count = db.execute(
        select(func.count()).select_from(Video).where(Video.user_id == current_user.id)
    ).scalar_one()
    recent_jobs = [
        {
            "id": str(job.id),
            "type": job.type,
            "status": job.status,
            "progress_step": job.progress_step or "",
            "created_at": job.created_at.isoformat(),
        }
        for job in JobRepository(db).list_for_user(current_user.id, limit=5)
    ]
    return DashboardSummary(
        plan=current_user.plan,
        credits_balance=current_user.credits_balance,
        avatar_count=avatar_count,
        video_count=video_count,
        recent_jobs=recent_jobs,
        subscription_status=current_user.subscription_status,
    )
