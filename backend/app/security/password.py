from passlib.context import CryptContext

from app.core.errors import AppError

password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

COMMON_PASSWORDS = {
    "password",
    "password1",
    "password12",
    "password123",
    "12345678",
    "123456789",
    "qwerty123",
    "letmein123",
    "admin1234",
    "welcome1",
}


def hash_password(password: str) -> str:
    return password_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return password_context.verify(password, password_hash)


def validate_password_strength(password: str, email: str | None = None) -> None:
    normalized = password.lower()
    if normalized in COMMON_PASSWORDS:
        raise AppError("WEAK_PASSWORD", "Choose a less common password.", 422)
    if len(password) < 10:
        raise AppError("WEAK_PASSWORD", "Password must be at least 10 characters.", 422)
    classes = [
        any(character.islower() for character in password),
        any(character.isupper() for character in password),
        any(character.isdigit() for character in password),
        any(not character.isalnum() for character in password),
    ]
    if sum(classes) < 3:
        raise AppError("WEAK_PASSWORD", "Password must use at least three character types.", 422)
    if email:
        local_part = email.split("@", 1)[0].lower()
        if len(local_part) >= 4 and local_part in normalized:
            raise AppError("WEAK_PASSWORD", "Password must not contain your email name.", 422)
