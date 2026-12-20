from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.exceptions import AppException
from app.models.booking import Booking
from app.models.specialist import Specialist
from app.repositories.base import BaseRepository


class BookingRepository(BaseRepository[Booking]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Booking)

    async def get_by_booking_uid(self, booking_uid: str) -> Booking | None:
        stmt = (
            select(Booking)
            .where(Booking.booking_uid == booking_uid)
            .options(
                selectinload(Booking.specialist).selectinload(Specialist.user),
                selectinload(Booking.client),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_idempotency_key(self, key: str) -> Booking | None:
        stmt = select(Booking).where(Booking.idempotency_key == key)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_overlapping_active(
        self, specialist_id: UUID, start_utc: datetime, end_utc: datetime
    ) -> list[Booking]:
        stmt = select(Booking).where(
            Booking.specialist_id == specialist_id,
            Booking.status == "ACTIVE",
            Booking.start_utc < end_utc,
            Booking.end_utc > start_utc,
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_active_in_range(
        self, specialist_id: UUID, start_utc: datetime, end_utc: datetime
    ) -> list[Booking]:
        return await self.get_overlapping_active(specialist_id, start_utc, end_utc)

    async def create_safe(self, **kwargs) -> Booking:
        try:
            return await self.create(**kwargs)
        except IntegrityError as e:
            error_str = str(e.orig).lower() if e.orig else ""
            if "exclusion" in error_str or "overlap" in error_str:
                raise AppException(
                    code="SLOT_TAKEN",
                    message="Slot is already taken",
                    status_code=409,
                    details={"slot_start_utc": str(kwargs.get("start_utc"))},
                ) from e
            if "unique" in error_str and "idempotency" in error_str:
                raise AppException(
                    code="INVALID_IDEMPOTENCY_KEY",
                    message="Idempotency key already used",
                    status_code=409,
                ) from e
            raise

    async def get_upcoming(self, specialist_id: UUID, now: datetime) -> list[Booking]:
        stmt = (
            select(Booking)
            .where(
                Booking.specialist_id == specialist_id,
                Booking.status == "ACTIVE",
                Booking.start_utc > now,
            )
            .options(selectinload(Booking.client))
            .order_by(Booking.start_utc)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_past(self, specialist_id: UUID, now: datetime) -> list[Booking]:
        stmt = (
            select(Booking)
            .where(
                Booking.specialist_id == specialist_id,
                Booking.start_utc <= now,
            )
            .options(selectinload(Booking.client))
            .order_by(Booking.start_utc.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_cancelled(self, specialist_id: UUID) -> list[Booking]:
        stmt = (
            select(Booking)
            .where(
                Booking.specialist_id == specialist_id,
                Booking.status == "CANCELLED",
            )
            .options(selectinload(Booking.client))
            .order_by(Booking.start_utc.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
