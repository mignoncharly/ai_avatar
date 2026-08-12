import uuid

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.errors import AppError
from app.models.team import Team
from app.models.team_member import TeamMember
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.security.policies import ensure_pro_feature
from app.services.billing_service import BillingService


MANAGER_ROLES = {"owner", "admin"}


class TeamService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_user(self, user: User) -> list[Team]:
        statement = (
            select(Team)
            .options(selectinload(Team.members))
            .join(TeamMember, TeamMember.team_id == Team.id)
            .where(or_(Team.owner_user_id == user.id, TeamMember.user_id == user.id))
            .order_by(Team.created_at.desc())
        )
        return list(self.db.execute(statement).scalars().unique().all())

    def create(self, user: User, name: str) -> Team:
        user = BillingService(self.db).reconcile_user_entitlement(user)
        ensure_pro_feature(user, "Teams")
        team = Team(name=name, owner_user_id=user.id, plan=user.plan)
        self.db.add(team)
        self.db.commit()
        self.db.refresh(team)
        self.db.add(TeamMember(team_id=team.id, user_id=user.id, role="owner"))
        self.db.commit()
        self.db.refresh(team)
        return team

    def add_member(self, actor: User, team_id: uuid.UUID, email: str, role: str) -> TeamMember:
        actor = BillingService(self.db).reconcile_user_entitlement(actor)
        team = self._require_role(actor, team_id, MANAGER_ROLES)
        ensure_pro_feature(actor, "Teams")
        user = UserRepository(self.db).get_by_email(email)
        if user is None:
            raise AppError("TEAM_USER_NOT_FOUND", "User must sign up before being added to a team.", 404)
        member = TeamMember(team_id=team.id, user_id=user.id, role=role)
        self.db.add(member)
        self.db.commit()
        self.db.refresh(member)
        return member

    def update_member(self, actor: User, team_id: uuid.UUID, member_id: uuid.UUID, role: str) -> TeamMember:
        actor = BillingService(self.db).reconcile_user_entitlement(actor)
        self._require_role(actor, team_id, MANAGER_ROLES)
        ensure_pro_feature(actor, "Teams")
        member = self.db.get(TeamMember, member_id)
        if member is None or member.team_id != team_id:
            raise AppError("TEAM_MEMBER_NOT_FOUND", "Team member was not found.", 404)
        if member.role == "owner":
            raise AppError("TEAM_OWNER_IMMUTABLE", "Owner role cannot be changed.", 409)
        member.role = role
        self.db.add(member)
        self.db.commit()
        self.db.refresh(member)
        return member

    def delete_member(self, actor: User, team_id: uuid.UUID, member_id: uuid.UUID) -> None:
        actor = BillingService(self.db).reconcile_user_entitlement(actor)
        self._require_role(actor, team_id, MANAGER_ROLES)
        ensure_pro_feature(actor, "Teams")
        member = self.db.get(TeamMember, member_id)
        if member is None or member.team_id != team_id:
            raise AppError("TEAM_MEMBER_NOT_FOUND", "Team member was not found.", 404)
        if member.role == "owner":
            raise AppError("TEAM_OWNER_IMMUTABLE", "Owner cannot be removed.", 409)
        self.db.delete(member)
        self.db.commit()

    def _require_role(self, user: User, team_id: uuid.UUID, allowed_roles: set[str]) -> Team:
        team = self.db.get(Team, team_id)
        if team is None:
            raise AppError("TEAM_NOT_FOUND", "Team was not found.", 404)
        statement = select(TeamMember).where(TeamMember.team_id == team_id, TeamMember.user_id == user.id)
        member = self.db.execute(statement).scalar_one_or_none()
        if member is None or member.role not in allowed_roles:
            raise AppError("TEAM_FORBIDDEN", "You do not have permission for this team.", 403)
        return team
