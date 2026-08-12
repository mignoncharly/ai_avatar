from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.session import get_db
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.middleware.rate_limit import rate_limit_user
from app.security.cookies import ACCESS_COOKIE_NAME
from app.security.jwt import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    token = credentials.credentials if credentials else request.cookies.get(ACCESS_COOKIE_NAME)
    user_id = decode_access_token(token)
    if user_id is None:
        raise AppError(
            "INVALID_TOKEN",
            "Authentication credentials are invalid or expired.",
            401,
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = UserRepository(db).get_by_id(user_id)
    if user is None:
        raise AppError(
            "USER_NOT_FOUND",
            "Authentication credentials are invalid or expired.",
            401,
            headers={"WWW-Authenticate": "Bearer"},
        )

    rate_limit_user(request, user)
    return user
