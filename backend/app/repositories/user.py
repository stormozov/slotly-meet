from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, User)

    async def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def update_failed_login(
        self,
        user: User,
        count: int,
        first_failed_at=None,
        locked_until=None,
    ) -> User:
        user.failed_login_count = count
        user.first_failed_at = first_failed_at
        user.locked_until = locked_until
        await self.session.flush()
        return user
