from datetime import timedelta

from fastapi import Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.core.errors import AppError
from app.models.auth_session import AuthSession
from app.models.email_verification_token import EmailVerificationToken
from app.models.password_reset_token import PasswordResetToken
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.security.jwt import create_access_token
from app.security.password import hash_password, validate_password_strength, verify_password
from app.security.session_tokens import ensure_aware, generate_csrf_token, generate_session_token, hash_token, utc_now


class BrowserSession:
    def __init__(self, user: User, access_token: str, refresh_token: str, csrf_token: str) -> None:
        self.user = user
        self.access_token = access_token
        self.refresh_token = refresh_token
        self.csrf_token = csrf_token


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)

    def signup(self, email: str, password: str) -> tuple[User, str]:
        if self.users.get_by_email(email):
            raise AppError("EMAIL_ALREADY_REGISTERED", "An account with this email already exists.", 409)

        validate_password_strength(password, email)
        user = self.users.create(email=email, password_hash=hash_password(password))
        return user, create_access_token(user.id)

    def login(self, email: str, password: str) -> tuple[User, str]:
        user = self.users.get_by_email(email)
        if user is None:
            raise AppError("INVALID_CREDENTIALS", "Invalid email or password.", 401)
        self._ensure_login_not_locked(user)
        if not verify_password(password, user.password_hash):
            self._record_failed_login(user)
            raise AppError("INVALID_CREDENTIALS", "Invalid email or password.", 401)

        self._clear_failed_login_state(user)
        return user, create_access_token(user.id)

    def request_password_reset(self, email: str) -> str | None:
        user = self.users.get_by_email(email)
        if user is None:
            return None
        token = generate_session_token()
        reset_token = PasswordResetToken(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=utc_now() + timedelta(minutes=settings.password_reset_token_minutes),
        )
        self.db.add(reset_token)
        self.db.commit()
        return token

    def confirm_password_reset(self, token: str, new_password: str) -> None:
        reset_token = self._active_password_reset_token(token)
        if reset_token is None:
            raise AppError("INVALID_PASSWORD_RESET_TOKEN", "Password reset token is invalid or expired.", 400)
        user = self.users.get_by_id(reset_token.user_id)
        if user is None:
            raise AppError("INVALID_PASSWORD_RESET_TOKEN", "Password reset token is invalid or expired.", 400)

        validate_password_strength(new_password, user.email)
        user.password_hash = hash_password(new_password)
        user.failed_login_count = 0
        user.last_failed_login_at = None
        user.locked_until = None
        reset_token.used_at = utc_now()
        self._revoke_user_sessions(user)
        self.db.add(user)
        self.db.add(reset_token)
        self.db.commit()

    def request_email_verification(self, user: User) -> str | None:
        if user.email_verified_at is not None:
            return None
        token = generate_session_token()
        verification_token = EmailVerificationToken(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=utc_now() + timedelta(hours=settings.email_verification_token_hours),
        )
        self.db.add(verification_token)
        self.db.commit()
        return token

    def confirm_email_verification(self, token: str) -> User:
        verification_token = self._active_email_verification_token(token)
        if verification_token is None:
            raise AppError("INVALID_EMAIL_VERIFICATION_TOKEN", "Email verification token is invalid or expired.", 400)
        user = self.users.get_by_id(verification_token.user_id)
        if user is None:
            raise AppError("INVALID_EMAIL_VERIFICATION_TOKEN", "Email verification token is invalid or expired.", 400)

        user.email_verified_at = utc_now()
        verification_token.used_at = utc_now()
        self.db.add(user)
        self.db.add(verification_token)
        self.db.commit()
        self.db.refresh(user)
        return user

    def create_browser_session(self, user: User, request: Request) -> BrowserSession:
        refresh_token = generate_session_token()
        csrf_token = generate_csrf_token()
        session = AuthSession(
            user_id=user.id,
            token_hash=hash_token(refresh_token),
            user_agent=request.headers.get("user-agent"),
            ip_address=request.client.host if request.client else None,
            expires_at=utc_now() + timedelta(days=settings.refresh_token_expire_days),
        )
        self.db.add(session)
        self.db.commit()
        return BrowserSession(user, create_access_token(user.id), refresh_token, csrf_token)

    def refresh_browser_session(self, refresh_token: str | None, request: Request) -> BrowserSession:
        if not refresh_token:
            raise AppError("INVALID_REFRESH_TOKEN", "Session is invalid or expired.", 401)

        session = self._active_session(refresh_token)
        if session is None:
            raise AppError("INVALID_REFRESH_TOKEN", "Session is invalid or expired.", 401)

        user = self.users.get_by_id(session.user_id)
        if user is None:
            session.revoked_at = utc_now()
            self.db.add(session)
            self.db.commit()
            raise AppError("INVALID_REFRESH_TOKEN", "Session is invalid or expired.", 401)

        new_refresh_token = generate_session_token()
        csrf_token = generate_csrf_token()
        new_session = AuthSession(
            user_id=user.id,
            token_hash=hash_token(new_refresh_token),
            user_agent=request.headers.get("user-agent"),
            ip_address=request.client.host if request.client else None,
            expires_at=utc_now() + timedelta(days=settings.refresh_token_expire_days),
        )
        self.db.add(new_session)
        self.db.flush()
        session.revoked_at = utc_now()
        session.replaced_by_session_id = new_session.id
        self.db.add(session)
        self.db.commit()
        return BrowserSession(user, create_access_token(user.id), new_refresh_token, csrf_token)

    def revoke_browser_session(self, refresh_token: str | None) -> None:
        if not refresh_token:
            return
        session = self.db.execute(
            select(AuthSession).where(AuthSession.token_hash == hash_token(refresh_token))
        ).scalar_one_or_none()
        if session is None or session.revoked_at is not None:
            return
        session.revoked_at = utc_now()
        self.db.add(session)
        self.db.commit()

    def _active_session(self, refresh_token: str) -> AuthSession | None:
        session = self.db.execute(
            select(AuthSession).where(AuthSession.token_hash == hash_token(refresh_token))
        ).scalar_one_or_none()
        if session is None or session.revoked_at is not None:
            return None
        if ensure_aware(session.expires_at) <= utc_now():
            session.revoked_at = utc_now()
            self.db.add(session)
            self.db.commit()
            return None
        return session

    def _ensure_login_not_locked(self, user: User) -> None:
        if user.locked_until is None:
            return
        locked_until = ensure_aware(user.locked_until)
        if locked_until > utc_now():
            raise AppError("ACCOUNT_LOCKED", "Too many failed login attempts. Try again later.", 423)
        user.locked_until = None
        user.failed_login_count = 0
        self.db.add(user)
        self.db.commit()

    def _record_failed_login(self, user: User) -> None:
        user.failed_login_count += 1
        user.last_failed_login_at = utc_now()
        if user.failed_login_count >= settings.login_lockout_max_attempts:
            user.locked_until = utc_now() + timedelta(minutes=settings.login_lockout_minutes)
            self.db.add(user)
            self.db.commit()
            raise AppError("ACCOUNT_LOCKED", "Too many failed login attempts. Try again later.", 423)
        self.db.add(user)
        self.db.commit()

    def _clear_failed_login_state(self, user: User) -> None:
        if user.failed_login_count == 0 and user.locked_until is None and user.last_failed_login_at is None:
            return
        user.failed_login_count = 0
        user.last_failed_login_at = None
        user.locked_until = None
        self.db.add(user)
        self.db.commit()

    def _active_password_reset_token(self, token: str) -> PasswordResetToken | None:
        reset_token = self.db.execute(
            select(PasswordResetToken).where(
                PasswordResetToken.token_hash == hash_token(token),
                PasswordResetToken.used_at.is_(None),
            )
        ).scalar_one_or_none()
        if reset_token is None:
            return None
        if ensure_aware(reset_token.expires_at) <= utc_now():
            return None
        return reset_token

    def _active_email_verification_token(self, token: str) -> EmailVerificationToken | None:
        verification_token = self.db.execute(
            select(EmailVerificationToken).where(
                EmailVerificationToken.token_hash == hash_token(token),
                EmailVerificationToken.used_at.is_(None),
            )
        ).scalar_one_or_none()
        if verification_token is None:
            return None
        if ensure_aware(verification_token.expires_at) <= utc_now():
            return None
        return verification_token

    def _revoke_user_sessions(self, user: User) -> None:
        active_sessions = self.db.execute(
            select(AuthSession).where(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None))
        ).scalars()
        now = utc_now()
        for session in active_sessions:
            session.revoked_at = now
            self.db.add(session)
