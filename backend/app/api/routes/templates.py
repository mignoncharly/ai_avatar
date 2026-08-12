import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.advanced import ScriptTemplateCreate, ScriptTemplateRead, ScriptTemplateUpdate
from app.services.template_service import TemplateService

router = APIRouter(prefix="/templates", tags=["templates"])


@router.get("", response_model=list[ScriptTemplateRead])
def list_templates(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[ScriptTemplateRead]:
    return TemplateService(db).list_for_user(current_user)


@router.post("", response_model=ScriptTemplateRead, status_code=201)
def create_template(
    payload: ScriptTemplateCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScriptTemplateRead:
    return TemplateService(db).create(current_user, payload)


@router.patch("/{template_id}", response_model=ScriptTemplateRead)
def update_template(
    template_id: uuid.UUID,
    payload: ScriptTemplateUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ScriptTemplateRead:
    return TemplateService(db).update(current_user, template_id, payload)


@router.delete("/{template_id}", status_code=204)
def delete_template(
    template_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    TemplateService(db).delete(current_user, template_id)
