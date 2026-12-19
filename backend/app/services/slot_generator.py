import zoneinfo
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.booking import Booking
from app.models.schedule import ScheduleException, ScheduleRule
from app.models.specialist import Specialist
from app.repositories.booking import BookingRepository
from app.repositories.schedule import (
    ScheduleExceptionRepository,
    ScheduleRuleRepository,
)


class SlotGenerator:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.rule_repo = ScheduleRuleRepository(session)
        self.exception_repo = ScheduleExceptionRepository(session)
        self.booking_repo = BookingRepository(session)

    async def generate(
        self,
        specialist: Specialist,
        start_date: date,
        end_date: date,
    ) -> list[datetime]:
        tz = zoneinfo.ZoneInfo(specialist.timezone)
        now_utc = datetime.now(UTC)
        min_notice = timedelta(minutes=specialist.min_notice)

        rules = []
        for day in range(1, 8):
            day_rules = await self.rule_repo.get_by_specialist_and_day(
                specialist.id, day
            )
            rules.extend(day_rules)

        exceptions = await self.exception_repo.get_by_specialist_and_date_range(
            specialist.id, start_date, end_date
        )
        exceptions_by_date = {e.exception_date: e for e in exceptions}

        bookings = await self.booking_repo.get_active_in_range(
            specialist.id,
            datetime.combine(start_date, time.min, tzinfo=UTC),
            datetime.combine(end_date, time.max, tzinfo=UTC),
        )

        slots: list[datetime] = []
        current = start_date
        while current <= end_date:
            day_slots = self._generate_for_day(
                current,
                rules,
                exceptions_by_date.get(current),
                bookings,
                tz,
                specialist,
            )
            slots.extend(day_slots)
            current += timedelta(days=1)

        return [s for s in slots if s >= now_utc + min_notice]

    def _generate_for_day(
        self,
        day: date,
        rules: list[ScheduleRule],
        exception: ScheduleException | None,
        bookings: list[Booking],
        tz: zoneinfo.ZoneInfo,
        specialist: Specialist,
    ) -> list[datetime]:
        if exception and exception.is_blocked:
            return []

        intervals = []
        if exception and not exception.is_blocked:
            if exception.custom_start and exception.custom_end:
                slot_dur = rules[0].slot_duration if rules else 60
                buf_before = rules[0].buffer_before if rules else 0
                buf_after = rules[0].buffer_after if rules else 0
                intervals.append(
                    (
                        exception.custom_start,
                        exception.custom_end,
                        slot_dur,
                        buf_before,
                        buf_after,
                    )
                )
        else:
            weekday = day.isoweekday()
            for rule in rules:
                if rule.day_of_week == weekday:
                    intervals.append(
                        (
                            rule.start_local,
                            rule.end_local,
                            rule.slot_duration,
                            rule.buffer_before,
                            rule.buffer_after,
                        )
                    )

        result = []
        for start_local, end_local, slot_dur, buf_before, buf_after in intervals:
            local_start = datetime.combine(day, start_local, tzinfo=tz)
            local_end = datetime.combine(day, end_local, tzinfo=tz)

            slot_duration = timedelta(minutes=slot_dur)
            buffer_before = timedelta(minutes=buf_before)
            buffer_after = timedelta(minutes=buf_after)

            current = local_start
            while current + slot_duration + buffer_after <= local_end:
                slot_utc = current.astimezone(UTC)
                if not self._conflicts(
                    slot_utc, slot_duration, bookings, buffer_before, buffer_after
                ):
                    result.append(slot_utc)
                current += slot_duration

        return result

    def _conflicts(
        self,
        slot_start: datetime,
        slot_duration: timedelta,
        bookings: list[Booking],
        buffer_before: timedelta,
        buffer_after: timedelta,
    ) -> bool:
        slot_end = slot_start + slot_duration
        for b in bookings:
            b_start = b.start_utc - buffer_before
            b_end = b.end_utc + buffer_after
            if slot_start < b_end and slot_end > b_start:
                return True
        return False
