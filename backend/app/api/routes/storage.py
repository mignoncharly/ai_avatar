from fastapi import APIRouter

from app.core.errors import AppError

router = APIRouter(prefix="/storage", tags=["storage"])


@router.put("/uploads/{token}", status_code=410)
async def upload_to_storage(token: str) -> None:
    raise AppError("UPLOAD_PROXY_DISABLED", "Backend upload proxy is disabled. Request a new upload URL.", 410)
