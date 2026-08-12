import ipaddress

from fastapi import Header, Request

from app.config import settings
from app.core.errors import AppError


def require_internal_token(x_internal_token: str | None = Header(default=None, alias="X-Internal-Token")) -> None:
    if not settings.internal_api_token:
        raise AppError("INTERNAL_API_DISABLED", "Internal API token is not configured.", 404)
    if x_internal_token != settings.internal_api_token:
        raise AppError("INTERNAL_API_FORBIDDEN", "Internal API token is invalid.", 403)


def require_internal_network(request: Request) -> None:
    allowed_cidrs = _configured_networks()
    if not allowed_cidrs:
        return

    client_host = request.client.host if request.client else ""
    try:
        client_ip = ipaddress.ip_address(client_host)
    except ValueError as exc:
        raise AppError("INTERNAL_NETWORK_FORBIDDEN", "Client network is not allowed.", 403) from exc

    if not any(client_ip in network for network in allowed_cidrs):
        raise AppError("INTERNAL_NETWORK_FORBIDDEN", "Client network is not allowed.", 403)


def require_internal_access(request: Request, x_internal_token: str | None = Header(default=None, alias="X-Internal-Token")) -> None:
    require_internal_network(request)
    require_internal_token(x_internal_token)


def _configured_networks() -> list[ipaddress.IPv4Network | ipaddress.IPv6Network]:
    networks = []
    for value in settings.internal_allowed_cidrs.split(","):
        cidr = value.strip()
        if not cidr:
            continue
        try:
            networks.append(ipaddress.ip_network(cidr, strict=False))
        except ValueError as exc:
            raise AppError("INTERNAL_NETWORK_CONFIG_INVALID", "Internal network allowlist is invalid.", 500) from exc
    return networks
