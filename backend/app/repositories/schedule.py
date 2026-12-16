from datetime import date
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.schedule import ScheduleException, ScheduleRule
from app.repositories.base import BaseRepository


class ScheduleRuleRepository(BaseRepository[ScheduleRule]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, ScheduleRule)

    async def get_by_specialist_and_day(
        self, specialist_id: UUID, day_of_week: int
    ) -> list[ScheduleRule]:
        stmt = select(ScheduleRule).where(
            ScheduleRule.specialist_id == specialist_id,
            ScheduleRule.day_of_week == day_of_week,
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def replace_for_specialist(
        self, specialist_id: UUID, rules: list[dict]
    ) -> None:
        await self.session.execute(
            delete(ScheduleRule).where(ScheduleRule.specialist_id == specialist_id)
        )
        for rule_data in rules:
            rule = ScheduleRule(specialist_id=specialist_id, **rule_data)
            self.session.add(rule)
        await self.session.flush()


class ScheduleExceptionRepository(BaseRepository[ScheduleException]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, ScheduleException)

    async def get_by_specialist_and_date_range(
        self, specialist_id: UUID, start_date: date, end_date: date
    ) -> list[ScheduleException]:
        stmt = select(ScheduleException).where(
            ScheduleException.specialist_id == specialist_id,
            ScheduleException.exception_date >= start_date,
            ScheduleException.exception_date <= end_date,
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
