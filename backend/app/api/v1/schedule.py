from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_specialist, get_db
from app.models.specialist import Specialist
from app.repositories.schedule import (
    ScheduleExceptionRepository,
    ScheduleRuleRepository,
)
from app.schemas.schedule import (
    ScheduleExceptionIn,
    ScheduleExceptionOut,
    ScheduleRuleOut,
    ScheduleUpdate,
)
from app.services.schedule import ScheduleService

router = APIRouter(prefix="/me/schedule", tags=["schedule"])


@router.get("/rules", response_model=list[ScheduleRuleOut])
async def get_rules(
    specialist: Annotated[Specialist, Depends(get_current_specialist)],
    session: AsyncSession = Depends(get_db),
):
    repo = ScheduleRuleRepository(session)
    rules = []
    for day in range(1, 8):
        day_rules = await repo.get_by_specialist_and_day(specialist.id, day)
        rules.extend(day_rules)
    return [
        ScheduleRuleOut(
            id=str(r.id),
            day_of_week=r.day_of_week,
            start_local=r.start_local,
            end_local=r.end_local,
            slot_duration=r.slot_duration,
            buffer_before=r.buffer_before,
            buffer_after=r.buffer_after,
        )
        for r in rules
    ]


@router.put("/rules")
async def update_rules(
    data: ScheduleUpdate,
    specialist: Annotated[Specialist, Depends(get_current_specialist)],
    session: AsyncSession = Depends(get_db),
):
    service = ScheduleService(session)
    await service.update_rules(specialist.id, data.rules)
    return {"status": "ok"}


@router.get("/exceptions", response_model=list[ScheduleExceptionOut])
async def get_exceptions(
    specialist: Annotated[Specialist, Depends(get_current_specialist)],
    session: AsyncSession = Depends(get_db),
):
    repo = ScheduleExceptionRepository(session)
    exceptions = await repo.get_by_specialist_and_date_range(
        specialist.id, date.today(), date.today() + timedelta(days=90)
    )
    return [
        ScheduleExceptionOut(
            id=str(e.id),
            exception_date=e.exception_date,
            is_blocked=e.is_blocked,
            start_local=e.custom_start,
            end_local=e.custom_end,
        )
        for e in exceptions
    ]


@router.put("/exceptions")
async def upsert_exception(
    data: ScheduleExceptionIn,
    specialist: Annotated[Specialist, Depends(get_current_specialist)],
    session: AsyncSession = Depends(get_db),
):
    service = ScheduleService(session)
    await service.create_or_update_exception(specialist.id, data, specialist.timezone)
    return {"status": "ok"}
