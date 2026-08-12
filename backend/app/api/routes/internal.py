from fastapi import APIRouter, Depends
from fastapi import status
from fastapi.responses import JSONResponse

from app.api.dependencies.internal import require_internal_access
from app.deployment.startup_checks import run_startup_checks
from app.services.provider_health_service import ProviderHealthService
from app.services.redis_service import get_redis_client
from app.workers.queues import QUEUE_DEFINITIONS

router = APIRouter(prefix="/internal", tags=["internal"], dependencies=[Depends(require_internal_access)])


@router.get("/provider-health")
def provider_health() -> dict[str, dict[str, object]]:
    return ProviderHealthService().snapshot()


@router.get("/queues")
def queues() -> dict[str, list[dict[str, object]]]:
    redis_client = get_redis_client()
    queue_snapshots = []
    for queue in QUEUE_DEFINITIONS:
        try:
            depth = int(redis_client.llen(queue.name))
        except Exception:
            depth = -1
        queue_snapshots.append(
            {
                "name": queue.name,
                "worker_name": queue.worker_name,
                "purpose": queue.purpose,
                "depth": depth,
            }
        )
    return {"queues": queue_snapshots}


@router.get("/startup-checks")
def detailed_startup_checks() -> JSONResponse:
    checks = run_startup_checks()
    all_ok = all(check.ok for check in checks)
    return JSONResponse(
        status_code=status.HTTP_200_OK if all_ok else status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "status": "ok" if all_ok else "failed",
            "checks": [{"name": check.name, "ok": check.ok, "message": check.message} for check in checks],
        },
    )
