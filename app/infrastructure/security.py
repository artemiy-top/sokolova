"""Хеширование паролей (scrypt из стандартной библиотеки) и JWT-токены."""
import hashlib
import hmac
import os
from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt

from app.core.config import settings
from app.domain.exceptions import InvalidCredentials
from app.domain.interfaces.security import PasswordHasher


class ScryptHasher(PasswordHasher):
    N, R, P = 2**14, 8, 1

    def __init__(self):
        self.dummy_hash = self.hash("dummy-password")

    def _digest(self, password: str, salt: bytes) -> bytes:
        return hashlib.scrypt(
            password.encode(), salt=salt, n=self.N, r=self.R, p=self.P, dklen=32
        )

    def hash(self, password: str) -> str:
        salt = os.urandom(16)  # у каждого пароля своя соль
        return f"scrypt${salt.hex()}${self._digest(password, salt).hex()}"

    def verify(self, password: str, stored: str) -> bool:
        try:
            _, salt, digest = stored.split("$")
            expected = bytes.fromhex(digest)
            actual = self._digest(password, bytes.fromhex(salt))
        except ValueError:
            return False
        return hmac.compare_digest(actual, expected)


def create_token(user_id: UUID) -> str:
    expires = datetime.now(UTC) + timedelta(minutes=settings.token_minutes)
    payload = {"sub": str(user_id), "exp": expires}
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_token(token: str) -> UUID:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        return UUID(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise InvalidCredentials("Недействительный токен") from exc
