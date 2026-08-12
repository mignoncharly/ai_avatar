import logging
from collections.abc import Callable

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.db.session import get_db
from app.middleware.rate_limit import rate_limited_auth_dependency
from app.config import settings
from app.core.i18n import locale_from_accept_language
from app.schemas.auth import (
    AuthResponse,
    EmailVerificationConfirmRequest,
    EmailVerificationRequestResponse,
    LoginRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    PasswordResetRequestResponse,
    SignupRequest,
    StatusResponse,
)
from app.schemas.user import UserRead
from app.security.cookies import REFRESH_COOKIE_NAME, clear_auth_cookies, set_auth_cookies
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService
from app.services.email_service import EmailService
from app.models.user import User

router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)


@router.post("/signup", response_model=AuthResponse, status_code=201)
def signup(
    payload: SignupRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    _: None = Depends(rate_limited_auth_dependency),
) -> AuthResponse:
    auth = AuthService(db)
    locale = locale_from_accept_language(request.headers.get("accept-language"))
    user, access_token = auth.signup(payload.email, payload.password)
    verification_token = auth.request_email_verification(user)
    _send_email_safely(
        lambda: EmailService().send_email_verification(user.email, verification_token, locale=locale),
        template="email_verification",
    )
    browser_session = auth.create_browser_session(user, request)
    set_auth_cookies(response, browser_session.access_token, browser_session.refresh_token, browser_session.csrf_token)
    AuditService(db).record("auth.signup", request, user=user)
    return AuthResponse(access_token=access_token, user=user)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    _: None = Depends(rate_limited_auth_dependency),
) -> AuthResponse:
    auth = AuthService(db)
    user, access_token = auth.login(payload.email, payload.password)
    browser_session = auth.create_browser_session(user, request)
    set_auth_cookies(response, browser_session.access_token, browser_session.refresh_token, browser_session.csrf_token)
    AuditService(db).record("auth.login", request, user=user)
    return AuthResponse(access_token=access_token, user=user)


@router.post("/refresh", response_model=AuthResponse)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)) -> AuthResponse:
    browser_session = AuthService(db).refresh_browser_session(request.cookies.get(REFRESH_COOKIE_NAME), request)
    set_auth_cookies(response, browser_session.access_token, browser_session.refresh_token, browser_session.csrf_token)
    AuditService(db).record("auth.refresh", request, user=browser_session.user)
    return AuthResponse(access_token=browser_session.access_token, user=browser_session.user)


@router.get("/session", response_model=UserRead)
def session(current_user: User = Depends(get_current_user)) -> UserRead:
    return current_user


@router.post("/password-reset/request", response_model=PasswordResetRequestResponse, status_code=202)
def request_password_reset(
    payload: PasswordResetRequest,
    request: Request,
    db: Session = Depends(get_db),
    _: None = Depends(rate_limited_auth_dependency),
) -> PasswordResetRequestResponse:
    locale = locale_from_accept_language(request.headers.get("accept-language"))
    token = AuthService(db).request_password_reset(payload.email)
    _send_email_safely(
        lambda: EmailService().send_password_reset(payload.email, token, locale=locale),
        template="password_reset",
    )
    return PasswordResetRequestResponse(reset_token=token if settings.app_env != "production" else None)


@router.post("/password-reset/confirm", response_model=StatusResponse)
def confirm_password_reset(
    payload: PasswordResetConfirmRequest,
    db: Session = Depends(get_db),
    _: None = Depends(rate_limited_auth_dependency),
) -> StatusResponse:
    AuthService(db).confirm_password_reset(payload.token, payload.new_password)
    return StatusResponse(status="password_reset")


@router.post("/email-verification/request", response_model=EmailVerificationRequestResponse, status_code=202)
def request_email_verification(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmailVerificationRequestResponse:
    locale = locale_from_accept_language(request.headers.get("accept-language"))
    token = AuthService(db).request_email_verification(current_user)
    _send_email_safely(
        lambda: EmailService().send_email_verification(current_user.email, token, locale=locale),
        template="email_verification",
    )
    return EmailVerificationRequestResponse(verification_token=token if settings.app_env != "production" else None)


@router.post("/email-verification/confirm", response_model=UserRead)
def confirm_email_verification(payload: EmailVerificationConfirmRequest, db: Session = Depends(get_db)) -> UserRead:
    return AuthService(db).confirm_email_verification(payload.token)


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)) -> dict[str, str]:
    AuthService(db).revoke_browser_session(request.cookies.get(REFRESH_COOKIE_NAME))
    clear_auth_cookies(response)
    AuditService(db).record("auth.logout", request)
    return {"status": "logged_out"}


def _send_email_safely(send_email: Callable[[], None], template: str) -> None:
    try:
        send_email()
    except Exception:
        logger.exception("email delivery failed", extra={"template": template})
