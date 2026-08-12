from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.usage_log import UsageLog
from app.models.user import User
from app.repositories.video_repository import VideoRepository
from app.schemas.usage import UsageLogRead
from app.schemas.video import VideoRead

router = APIRouter(prefix="/history", tags=["history"])


@router.get("/videos", response_model=list[VideoRead])
def video_history(
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[VideoRead]:
    return VideoRepository(db).list_for_user(current_user.id, status=status, limit=limit, offset=offset)


@router.get("/usage", response_model=list[UsageLogRead])
def usage_history(
    action: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[UsageLogRead]:
    statement = (
        select(UsageLog)
        .where(UsageLog.user_id == current_user.id)
        .order_by(UsageLog.timestamp.desc())
        .limit(limit)
        .offset(offset)
    )
    if action:
        statement = statement.where(UsageLog.action == action)
    return list(db.execute(statement).scalars().all())
