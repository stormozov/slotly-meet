import zoneinfo
from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import AppException
from app.repositories.schedule import (
    ScheduleExceptionRepository,
    ScheduleRuleRepository,
)
from app.schemas.schedule import ScheduleExceptionIn, ScheduleRuleIn
from app.services.schedule_validator import check_intervals_overlap


class ScheduleService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.rule_repo = ScheduleRuleRepository(session)
        self.exception_repo = ScheduleExceptionRepository(session)

    async def update_rules(
        self, specialist_id: UUID, rules: list[ScheduleRuleIn]
    ) -> None:
        if not rules:
            raise AppException("EMPTY_SCHEDULE", "Schedule cannot be empty", 422)

        check_intervals_overlap(rules)

        for rule in rules:
            duration = (
                datetime.combine(datetime.min, rule.end_local)
                - datetime.combine(datetime.min, rule.start_local)
            ).total_seconds() / 60
            needed = rule.slot_duration + rule.buffer_before + rule.buffer_after
            if needed > duration:
                raise AppException(
                    "BUFFER_EXCEEDS_INTERVAL",
                    "Buffer exceeds interval",
                    422,
                    {
                        "interval_minutes": int(duration),
                        "slot_duration": rule.slot_duration,
                        "buffer_before": rule.buffer_before,
                        "buffer_after": rule.buffer_after,
                        "max_slot_duration": int(duration)
                        - rule.buffer_before
                        - rule.buffer_after,
                    },
                )

        rule_dicts = [r.model_dump() for r in rules]
        await self.rule_repo.replace_for_specialist(specialist_id, rule_dicts)
        await self.session.commit()

    async def create_or_update_exception(
        self, specialist_id: UUID, data: ScheduleExceptionIn, timezone: str
    ) -> None:
        today = datetime.now(zoneinfo.ZoneInfo(timezone)).date()
        if data.exception_date < today:
            raise AppException("VALIDATION_ERROR", "Date cannot be in the past", 422)
        if (data.exception_date - today).days > 90:
            raise AppException("VALIDATION_ERROR", "Date exceeds 90 days limit", 422)

        if not data.is_blocked:
            if not data.start_local or not data.end_local:
                raise AppException(
                    "VALIDATION_ERROR",
                    "start_local and end_local required when not blocked",
                    422,
                )

        existing = await self.exception_repo.get_by_specialist_and_date_range(
            specialist_id, data.exception_date, data.exception_date
        )
        for ex in existing:
            await self.exception_repo.delete(ex)

        await self.exception_repo.create(
            specialist_id=specialist_id,
            exception_date=data.exception_date,
            is_blocked=data.is_blocked,
            custom_start=data.start_local,
            custom_end=data.end_local,
        )
        await self.session.commit()
