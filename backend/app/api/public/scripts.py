from fastapi import APIRouter, Header, Depends
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db
from app.schemas.script import ScriptGenerateRequest, ScriptGenerateResponse
from app.services.api_key_service import ApiKeyService
from app.services.llm_service import LLMService

router = APIRouter(prefix="/scripts", tags=["public-scripts"])


@router.post("/generate", response_model=ScriptGenerateResponse)
def public_generate_script(
    payload: ScriptGenerateRequest,
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> ScriptGenerateResponse:
    if not authorization or not authorization.startswith("Bearer "):
        raise AppError("API_KEY_REQUIRED", "Bearer API key is required.", 401)
    api_key_service = ApiKeyService(db)
    principal = api_key_service.authorize_public_request(
        authorization.removeprefix("Bearer ").strip(),
        endpoint="public.scripts.generate",
    )
    response = ScriptGenerateResponse(
        script=LLMService().generate_script_from_topic(payload.topic, payload.language, payload.template)
    )
    api_key_service.record_usage(principal, endpoint="public.scripts.generate")
    return response
