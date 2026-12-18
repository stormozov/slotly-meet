from collections.abc import AsyncGenerator
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.security import verify_access_token
from app.exceptions import AppException
from app.models.user import User
from app.repositories.user import UserRepository

security = HTTPBearer(auto_error=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    session: AsyncSession = Depends(get_db),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppException("UNAUTHORIZED", "Not authenticated", 401)

    user_id_str = verify_access_token(credentials.credentials)
    if user_id_str is None:
        raise AppException("UNAUTHORIZED", "Invalid or expired token", 401)

    try:
        user_id = UUID(user_id_str)
    except ValueError:
        raise AppException("UNAUTHORIZED", "Invalid token subject", 401)

    user_repo = UserRepository(session)
    user = await user_repo.get_by_id(user_id)
    if user is None:
        raise AppException("UNAUTHORIZED", "User not found", 401)

    return user


async def get_current_specialist(
    user: Annotated[User, Depends(get_current_user)],
    session: AsyncSession = Depends(get_db),
):
    from app.repositories.specialist import SpecialistRepository

    spec_repo = SpecialistRepository(session)
    specialist = await spec_repo.get_by_user_id(user.id)
    if specialist is None:
        raise AppException("UNAUTHORIZED", "Specialist profile not found", 401)
    return specialist
