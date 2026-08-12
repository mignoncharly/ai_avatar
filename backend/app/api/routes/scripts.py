from fastapi import APIRouter, Depends

from app.api.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.script import ScriptGenerateRequest, ScriptGenerateResponse
from app.services.llm_service import LLMService

router = APIRouter(prefix="/scripts", tags=["scripts"])


@router.post("/generate", response_model=ScriptGenerateResponse)
def generate_script(payload: ScriptGenerateRequest, current_user: User = Depends(get_current_user)) -> ScriptGenerateResponse:
    return ScriptGenerateResponse(
        script=LLMService().generate_script_from_topic(payload.topic, payload.language, payload.template)
    )
