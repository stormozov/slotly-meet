from datetime import datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import AppException
from app.repositories.schedule import ScheduleRuleRepository
from app.schemas.schedule import ScheduleRuleIn


class ScheduleService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.rule_repo = ScheduleRuleRepository(session)

    async def update_rules(
        self, specialist_id: UUID, rules: list[ScheduleRuleIn]
    ) -> None:
        if not rules:
            raise AppException("EMPTY_SCHEDULE", "Schedule cannot be empty", 422)

        by_day: dict[int, list[ScheduleRuleIn]] = {}
        for rule in rules:
            by_day.setdefault(rule.day_of_week, []).append(rule)

        for day, day_rules in by_day.items():
            day_rules.sort(key=lambda r: r.start_local)
            for i in range(len(day_rules) - 1):
                if day_rules[i].end_local > day_rules[i + 1].start_local:
                    raise AppException(
                        "INTERVALS_OVERLAP",
                        "Intervals overlap",
                        422,
                        {
                            "day_of_week": day,
                            "intervals": [
                                {
                                    "start": str(day_rules[i].start_local),
                                    "end": str(day_rules[i].end_local),
                                },
                                {
                                    "start": str(day_rules[i + 1].start_local),
                                    "end": str(day_rules[i + 1].end_local),
                                },
                            ],
                        },
                    )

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
