import uuid
from typing import Protocol

from app.core.errors import AppError


class OwnedResource(Protocol):
    user_id: uuid.UUID


def ensure_owner(resource: OwnedResource | None, user_id: uuid.UUID, resource_name: str) -> OwnedResource:
    if resource is None:
        raise AppError(f"{resource_name.upper()}_NOT_FOUND", f"{resource_name.title()} was not found.", 404)
    if resource.user_id != user_id:
        raise AppError("RESOURCE_FORBIDDEN", "You do not have access to this resource.", 403)
    return resource
