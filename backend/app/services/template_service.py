import uuid

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.script_template import ScriptTemplate
from app.models.user import User
from app.schemas.advanced import ScriptTemplateCreate, ScriptTemplateUpdate


class TemplateService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_user(self, user: User) -> list[ScriptTemplate]:
        statement = (
            select(ScriptTemplate)
            .where(or_(ScriptTemplate.user_id == user.id, ScriptTemplate.is_public.is_(True)))
            .order_by(ScriptTemplate.is_public.asc(), ScriptTemplate.created_at.desc())
        )
        return list(self.db.execute(statement).scalars().all())

    def create(self, user: User, payload: ScriptTemplateCreate) -> ScriptTemplate:
        template = ScriptTemplate(user_id=user.id, **payload.model_dump())
        self.db.add(template)
        self.db.commit()
        self.db.refresh(template)
        return template

    def update(self, user: User, template_id: uuid.UUID, payload: ScriptTemplateUpdate) -> ScriptTemplate:
        template = self._owned_template(user, template_id)
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(template, key, value)
        self.db.add(template)
        self.db.commit()
        self.db.refresh(template)
        return template

    def delete(self, user: User, template_id: uuid.UUID) -> None:
        template = self._owned_template(user, template_id)
        self.db.delete(template)
        self.db.commit()

    def _owned_template(self, user: User, template_id: uuid.UUID) -> ScriptTemplate:
        template = self.db.get(ScriptTemplate, template_id)
        if template is None:
            raise AppError("TEMPLATE_NOT_FOUND", "Template was not found.", 404)
        if template.user_id != user.id:
            raise AppError("TEMPLATE_FORBIDDEN", "You cannot modify this template.", 403)
        return template
