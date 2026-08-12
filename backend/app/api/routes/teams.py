import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.advanced import TeamCreate, TeamMemberCreate, TeamMemberRead, TeamMemberUpdate, TeamRead
from app.services.team_service import TeamService

router = APIRouter(prefix="/teams", tags=["teams"])


@router.get("", response_model=list[TeamRead])
def list_teams(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[TeamRead]:
    return TeamService(db).list_for_user(current_user)


@router.post("", response_model=TeamRead, status_code=201)
def create_team(payload: TeamCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> TeamRead:
    return TeamService(db).create(current_user, payload.name)


@router.post("/{team_id}/members", response_model=TeamMemberRead, status_code=201)
def add_member(
    team_id: uuid.UUID,
    payload: TeamMemberCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TeamMemberRead:
    return TeamService(db).add_member(current_user, team_id, payload.email, payload.role)


@router.patch("/{team_id}/members/{member_id}", response_model=TeamMemberRead)
def update_member(
    team_id: uuid.UUID,
    member_id: uuid.UUID,
    payload: TeamMemberUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TeamMemberRead:
    return TeamService(db).update_member(current_user, team_id, member_id, payload.role)


@router.delete("/{team_id}/members/{member_id}", status_code=204)
def delete_member(
    team_id: uuid.UUID,
    member_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    TeamService(db).delete_member(current_user, team_id, member_id)
