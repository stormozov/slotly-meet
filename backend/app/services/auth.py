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
from app.repositories.specialist import SpecialistRepository
from app.repositories.user import UserRepository


class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.user_repo = UserRepository(session)
        self.specialist_repo = SpecialistRepository(session)
        self.token_repo = RefreshTokenRepository(session)

    async def register(
        self,
        email: str,
        password: str,
        first_name: str,
        last_name: str,
        slug: str,
        timezone: str,
    ):
        if await self.user_repo.get_by_email(email):
            raise AppException("EMAIL_TAKEN", "Email already taken", 409)
        if not await self.specialist_repo.is_slug_available(slug):
            raise AppException("SLUG_TAKEN", "Slug already taken", 409)

        try:
            password_hash = hash_password(password)
            user = await self.user_repo.create(
                email=email,
                password_hash=password_hash,
                first_name=first_name,
                last_name=last_name,
            )
            await self.specialist_repo.create(
                user_id=user.id,
                slug=slug,
                timezone=timezone,
            )
            await self.session.commit()
            return await self._issue_tokens(user.id)
        except Exception:
            await self.session.rollback()
            raise

    async def login(self, email: str, password: str):
        user = await self.user_repo.get_by_email(email)
        if not user or not verify_password(password, user.password_hash):
            await self._handle_failed_login(user)
            raise AppException("INVALID_CREDENTIALS", "Invalid credentials", 401)

        await self.user_repo.update_failed_login(user, 0, None, None)
        await self.session.commit()
        return await self._issue_tokens(user.id)

    async def _handle_failed_login(self, user):
        if not user:
            return
        now = datetime.now(UTC)
        if user.locked_until and user.locked_until > now:
            retry_after = int((user.locked_until - now).total_seconds())
            raise AppException(
                "TOO_MANY_REQUESTS",
                "Too many requests",
                429,
                {"retry_after": retry_after},
            )

        if user.first_failed_at and (now - user.first_failed_at) > timedelta(
            minutes=15
        ):
            count = 1
            first_failed = now
        else:
            count = (user.failed_login_count or 0) + 1
            first_failed = user.first_failed_at or now

        locked_until = None
        if count >= 5:
            locked_until = now + timedelta(minutes=15)
            await self.user_repo.update_failed_login(
                user, count, first_failed, locked_until
            )
            await self.session.commit()
            raise AppException(
                "TOO_MANY_REQUESTS",
                "Too many requests",
                429,
                {"retry_after": 900},
            )

        await self.user_repo.update_failed_login(
            user, count, first_failed, locked_until
        )
        await self.session.commit()

    async def refresh(self, refresh_token: str):
        token_hash = sha256(refresh_token.encode()).hexdigest()
        db_token = await self.token_repo.get_active_by_hash(token_hash)
        if not db_token:
            raise AppException("REFRESH_TOKEN_INVALID", "Invalid refresh token", 401)
        await self.token_repo.revoke(db_token)
        await self.session.commit()
        return await self._issue_tokens(db_token.user_id)

    async def logout(self, refresh_token: str):
        token_hash = sha256(refresh_token.encode()).hexdigest()
        db_token = await self.token_repo.get_active_by_hash(token_hash)
        if db_token:
            await self.token_repo.revoke(db_token)
            await self.session.commit()

    async def _issue_tokens(self, user_id: UUID):
        access_token = create_access_token(str(user_id))
        plain_refresh, token_hash = create_refresh_token()
        expires_at = datetime.now(UTC) + timedelta(days=7)
        await self.token_repo.create(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        await self.session.commit()
        return {
            "access_token": access_token,
            "refresh_token": plain_refresh,
            "token_type": "bearer",
        }
