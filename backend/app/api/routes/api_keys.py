import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.advanced import ApiKeyCreate, ApiKeyCreateResponse, ApiKeyRead, ApiKeyUsageEventRead
from app.services.api_key_service import ApiKeyService

router = APIRouter(prefix="/api-keys", tags=["api-keys"])


@router.get("", response_model=list[ApiKeyRead])
def list_api_keys(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[ApiKeyRead]:
    return ApiKeyService(db).list_for_user(current_user)


@router.get("/usage", response_model=list[ApiKeyUsageEventRead])
def list_api_key_usage(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[ApiKeyUsageEventRead]:
    return ApiKeyService(db).list_usage_for_user(current_user)


@router.post("", response_model=ApiKeyCreateResponse, status_code=201)
def create_api_key(
    payload: ApiKeyCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApiKeyCreateResponse:
    api_key, token = ApiKeyService(db).create(current_user, payload.name)
    return ApiKeyCreateResponse(api_key=api_key, token=token)


@router.delete("/{key_id}", status_code=204)
def delete_api_key(
    key_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    ApiKeyService(db).delete(current_user, key_id)
