from datetime import UTC, datetime, timedelta

from app.core.security import (
    create_access_token,
    hash_password,
    verify_access_token,
    verify_password,
)


def test_password_hash_and_verify():
    password = "secret123"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("wrong", hashed)


def test_access_token_valid():
    token = create_access_token("user-id-123")
    subject = verify_access_token(token)
    assert subject == "user-id-123"


def test_access_token_expired():
    from jose import jwt

    from app.core.config import settings

    expire = datetime.now(UTC) - timedelta(minutes=1)
    token = jwt.encode(
        {"sub": "user-id", "exp": expire, "type": "access"},
        settings.secret_key,
        algorithm=settings.algorithm,
    )
    assert verify_access_token(token) is None
