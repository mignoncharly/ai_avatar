import json
import logging

from fastapi import APIRouter, Depends, Request, Response

from app.api.dependencies.auth import get_current_user
from app.config import settings
from app.core.errors import AppError
from app.middleware.rate_limit import PLAN_RATE_LIMITS
from app.models.user import User

router = APIRouter(prefix="/security", tags=["security"])
logger = logging.getLogger("app.security.csp")


@router.get("/session")
def security_session(
    request: Request,
    current_user: User = Depends(get_current_user),
) -> dict[str, object]:
    limit_factory = PLAN_RATE_LIMITS.get(current_user.plan, PLAN_RATE_LIMITS["free"])
    return {
        "user_id": str(current_user.id),
        "email": current_user.email,
        "plan": current_user.plan,
        "subscription_status": current_user.subscription_status,
        "rate_limit_rps": limit_factory(),
        "request_id": getattr(request.state, "request_id", None),
        "secure_transport": request.url.scheme == "https",
        "auth_mode": "bearer_token",
    }


@router.post("/csp-report", status_code=204)
async def collect_csp_report(request: Request) -> Response:
    body = await request.body()
    if len(body) > settings.csp_report_max_bytes:
        raise AppError("CSP_REPORT_TOO_LARGE", "CSP report is too large.", 413)

    try:
        payload = json.loads(body.decode("utf-8")) if body else {}
    except json.JSONDecodeError:
        payload = {"raw": body.decode("utf-8", errors="replace")}

    logger.warning(
        "content security policy report",
        extra={
            "request_id": getattr(request.state, "request_id", None),
            "user_agent": request.headers.get("user-agent"),
            "payload": payload,
        },
    )
    return Response(status_code=204)
