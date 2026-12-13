from __future__ import annotations

import uuid
from datetime import date, time

from sqlalchemy import Boolean, Date, ForeignKey, Integer, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class ScheduleRule(Base):
    __tablename__ = "schedule_rules"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    specialist_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("specialists.id"))
    day_of_week: Mapped[int] = mapped_column(Integer)  # 1-7
    start_local: Mapped[time] = mapped_column(Time)
    end_local: Mapped[time] = mapped_column(Time)
    slot_duration: Mapped[int] = mapped_column(Integer)
    buffer_before: Mapped[int] = mapped_column(Integer, default=0)
    buffer_after: Mapped[int] = mapped_column(Integer, default=0)

    specialist: Mapped[Specialist] = relationship(back_populates="schedule_rules")  # type: ignore[name-defined]


class ScheduleException(Base):
    __tablename__ = "schedule_exceptions"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    specialist_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("specialists.id"))
    exception_date: Mapped[date] = mapped_column(Date)
    is_blocked: Mapped[bool] = mapped_column(Boolean, default=True)
    custom_start: Mapped[time | None] = mapped_column(Time, nullable=True)
    custom_end: Mapped[time | None] = mapped_column(Time, nullable=True)

    specialist: Mapped[Specialist] = relationship(back_populates="schedule_exceptions")  # type: ignore[name-defined]
