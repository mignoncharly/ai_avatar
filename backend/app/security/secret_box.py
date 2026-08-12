import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.config import settings
from app.core.errors import AppError


def encrypt_secret(secret: str) -> str:
    return _fernet().encrypt(secret.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    try:
        return _fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise AppError("SECRET_DECRYPTION_FAILED", "Stored secret could not be decrypted.", 500) from exc


def secret_fingerprint(secret: str) -> str:
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()


def _fernet() -> Fernet:
    material = settings.webhook_secret_encryption_key or settings.jwt_secret_key
    if not material:
        raise AppError("SECRET_ENCRYPTION_NOT_CONFIGURED", "Secret encryption key is not configured.", 500)
    try:
        return Fernet(material.encode("utf-8"))
    except ValueError:
        derived_key = base64.urlsafe_b64encode(hashlib.sha256(material.encode("utf-8")).digest())
        return Fernet(derived_key)
