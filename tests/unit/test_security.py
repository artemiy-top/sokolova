from uuid import uuid4

import jwt
import pytest

from app.core.config import settings
from app.domain.exceptions import InvalidCredentials
from app.infrastructure.security import ScryptHasher, create_token, decode_token


def test_password_hash():
    hasher = ScryptHasher()
    stored = hasher.hash("secret123")
    assert "secret123" not in stored
    assert stored != hasher.hash("secret123")  # соль разная
    assert hasher.verify("secret123", stored)
    assert not hasher.verify("secret124", stored)
    assert not hasher.verify("secret123", "мусор")


def test_token_roundtrip():
    user_id = uuid4()
    assert decode_token(create_token(user_id)) == user_id


def test_bad_tokens():
    forged = jwt.encode({"sub": str(uuid4())}, "other-secret-0123456789abcdef012345", "HS256")
    for token in (forged, "abc", create_token(uuid4())[:-2]):
        with pytest.raises(InvalidCredentials):
            decode_token(token)
    assert settings.secret_key
