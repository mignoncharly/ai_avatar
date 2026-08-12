from fastapi import APIRouter, Header, Request, status
from fastapi.responses import JSONResponse, PlainTextResponse
from sqlalchemy import text

from app.api.dependencies.internal import require_internal_network
from app.config import settings
from app.core.errors import AppError
from app.deployment.startup_checks import run_startup_checks
from app.db.session import SessionLocal
from app.services.metrics_service import render_prometheus_metrics, set_gauge
from app.services.redis_service import get_redis_client

router = APIRouter()


@router.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy", "service": settings.app_name}


@router.get("/ready")
def readiness_check() -> JSONResponse:
    checks: dict[str, bool] = {
        "database": False,
        "redis": False,
    }

    try:
        with SessionLocal() as session:
            session.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception:
        checks["database"] = False
    set_gauge("readiness_check", 1 if checks["database"] else 0, check="database")

    try:
        redis_client = get_redis_client()
        checks["redis"] = bool(redis_client.ping())
    except Exception:
        checks["redis"] = False
    set_gauge("readiness_check", 1 if checks["redis"] else 0, check="redis")

    ready = all(checks.values())
    return JSONResponse(
        status_code=status.HTTP_200_OK if ready else status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"status": "ready" if ready else "not_ready", "checks": checks},
    )


@router.get("/startup-checks")
def startup_checks() -> JSONResponse:
    checks = run_startup_checks()
    all_ok = all(check.ok for check in checks)
    return JSONResponse(
        status_code=status.HTTP_200_OK if all_ok else status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "status": "ok" if all_ok else "failed",
            "checks": [{"name": check.name, "ok": check.ok} for check in checks],
        },
    )


@router.get("/metrics")
def metrics(request: Request, authorization: str | None = Header(default=None)) -> PlainTextResponse:
    if not settings.metrics_enabled:
        raise AppError("METRICS_DISABLED", "Metrics endpoint is disabled.", 404)
    if not settings.metrics_token:
        raise AppError("METRICS_TOKEN_REQUIRED", "Metrics token is not configured.", 503)
    require_internal_network(request)
    if authorization != f"Bearer {settings.metrics_token}":
        raise AppError("METRICS_FORBIDDEN", "Metrics token is invalid.", 403)
    return PlainTextResponse(render_prometheus_metrics(), media_type="text/plain; version=0.0.4")
