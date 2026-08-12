import ipaddress
import socket
from urllib.parse import urlparse

from app.core.errors import AppError

BLOCKED_HOST_SUFFIXES = (".localhost", ".local", ".internal", ".lan")


def validate_webhook_target_url(target_url: str) -> None:
    parsed = urlparse(target_url)
    if parsed.scheme.lower() != "https":
        raise AppError("WEBHOOK_URL_HTTPS_REQUIRED", "Webhook target URL must use HTTPS.", 422)
    if parsed.username or parsed.password:
        raise AppError("WEBHOOK_URL_FORBIDDEN", "Webhook target URL must not include credentials.", 422)
    hostname = parsed.hostname
    if not hostname:
        raise AppError("WEBHOOK_URL_INVALID", "Webhook target URL is invalid.", 422)

    normalized_host = hostname.rstrip(".").lower()
    if normalized_host == "localhost" or normalized_host.endswith(BLOCKED_HOST_SUFFIXES):
        raise AppError("WEBHOOK_URL_FORBIDDEN", "Webhook target host is not allowed.", 422)

    for ip_address in _resolve_host_ips(normalized_host, parsed.port or 443):
        if _is_blocked_ip(ip_address):
            raise AppError("WEBHOOK_URL_FORBIDDEN", "Webhook target resolves to a restricted network.", 422)


def _resolve_host_ips(hostname: str, port: int) -> set[ipaddress.IPv4Address | ipaddress.IPv6Address]:
    try:
        literal_ip = ipaddress.ip_address(hostname)
        return {literal_ip}
    except ValueError:
        pass

    try:
        records = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise AppError("WEBHOOK_URL_UNRESOLVABLE", "Webhook target host could not be resolved.", 422) from exc

    addresses: set[ipaddress.IPv4Address | ipaddress.IPv6Address] = set()
    for record in records:
        sockaddr = record[4]
        if not sockaddr:
            continue
        addresses.add(ipaddress.ip_address(sockaddr[0]))

    if not addresses:
        raise AppError("WEBHOOK_URL_UNRESOLVABLE", "Webhook target host could not be resolved.", 422)
    return addresses


def _is_blocked_ip(ip_address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return any(
        (
            ip_address.is_private,
            ip_address.is_loopback,
            ip_address.is_link_local,
            ip_address.is_reserved,
            ip_address.is_multicast,
            ip_address.is_unspecified,
        )
    )
