from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.specialist import Specialist
from app.repositories.base import BaseRepository


class SpecialistRepository(BaseRepository[Specialist]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Specialist)

    async def get_by_user_id(self, user_id: UUID) -> Specialist | None:
        stmt = select(Specialist).where(Specialist.user_id == user_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Specialist | None:
        stmt = (
            select(Specialist)
            .where(Specialist.slug == slug)
            .options(selectinload(Specialist.user))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def is_slug_available(self, slug: str) -> bool:
        return await self.get_by_slug(slug) is None
