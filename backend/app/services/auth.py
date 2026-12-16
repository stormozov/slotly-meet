from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.exceptions import AppException
from app.repositories.refresh_token import RefreshTokenRepository
from app.repositories.user import UserRepository


class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)
        self.token_repo = RefreshTokenRepository(session)

    async def register(
        self, email: str, password: str, first_name: str, last_name: str
    ):
        if await self.user_repo.get_by_email(email):
            raise AppException("EMAIL_TAKEN", "Email already taken", 409)
        password_hash = hash_password(password)
        user = await self.user_repo.create(
            email=email,
            password_hash=password_hash,
            first_name=first_name,
            last_name=last_name,
        )
        return await self._issue_tokens(user.id)

    async def login(self, email: str, password: str):
        user = await self.user_repo.get_by_email(email)
        if not user or not verify_password(password, user.password_hash):
            raise AppException("INVALID_CREDENTIALS", "Invalid credentials", 401)
        return await self._issue_tokens(user.id)

    async def refresh(self, refresh_token: str):
        token_hash = sha256(refresh_token.encode()).hexdigest()
        db_token = await self.token_repo.get_active_by_hash(token_hash)
        if not db_token:
            raise AppException("REFRESH_TOKEN_INVALID", "Invalid refresh token", 401)
        await self.token_repo.revoke(db_token)
        return await self._issue_tokens(db_token.user_id)

    async def logout(self, refresh_token: str):
        token_hash = sha256(refresh_token.encode()).hexdigest()
        db_token = await self.token_repo.get_active_by_hash(token_hash)
        if db_token:
            await self.token_repo.revoke(db_token)

    async def _issue_tokens(self, user_id: UUID):
        access_token = create_access_token(str(user_id))
        plain_refresh, token_hash = create_refresh_token()
        expires_at = datetime.now(UTC) + timedelta(days=7)
        await self.token_repo.create(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        return {
            "access_token": access_token,
            "refresh_token": plain_refresh,
            "token_type": "bearer",
        }
