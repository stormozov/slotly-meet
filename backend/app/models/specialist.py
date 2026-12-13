from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Specialist(Base):
    __tablename__ = "specialists"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), unique=True)
    slug: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    timezone: Mapped[str] = mapped_column(String(100))
    min_notice: Mapped[int] = mapped_column(Integer, default=60)
    onboarding_completed: Mapped[bool] = mapped_column(default=False)
    subscription_status: Mapped[str] = mapped_column(String(20), default="free")
    plan_code: Mapped[str] = mapped_column(String(20), default="free")

    user: Mapped[User] = relationship(  # type: ignore[name-defined]
        back_populates="specialist"
    )

    schedule_rules: Mapped[list[ScheduleRule]] = relationship(  # type: ignore[name-defined]
        back_populates="specialist"
    )

    schedule_exceptions: Mapped[list[ScheduleException]] = relationship(  # type: ignore[name-defined]
        back_populates="specialist"
    )

    bookings: Mapped[list[Booking]] = relationship(  # type: ignore[name-defined]
        back_populates="specialist"
    )
