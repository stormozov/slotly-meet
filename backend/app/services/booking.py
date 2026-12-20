from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import AppException
from app.models.specialist import Specialist
from app.repositories.booking import BookingRepository
from app.repositories.client import ClientRepository
from app.schemas.booking import BookingCreate


class BookingService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.booking_repo = BookingRepository(session)
        self.client_repo = ClientRepository(session)

    async def create_booking(
        self,
        specialist: Specialist,
        data: BookingCreate,
        idempotency_key: str,
    ) -> dict:
        existing = await self.booking_repo.get_by_idempotency_key(idempotency_key)
        if existing:
            return {
                "booking_uid": existing.booking_uid,
                "start_utc": existing.start_utc,
                "end_utc": existing.end_utc,
                "status": existing.status,
                "email_sent": False,
            }

        now = datetime.now(UTC)
        min_notice = timedelta(minutes=specialist.min_notice)
        if data.start_utc < now + min_notice:
            raise AppException(
                "MIN_NOTICE_VIOLATION",
                "Slot is too soon",
                422,
                {"min_notice_minutes": specialist.min_notice},
            )

        client = await self.client_repo.create(
            name=data.client_name.strip(),
            email=data.client_email.lower(),
        )

        slot_duration = timedelta(minutes=60)
        end_utc = data.start_utc + slot_duration

        booking = await self.booking_repo.create_safe(
            specialist_id=specialist.id,
            client_id=client.id,
            start_utc=data.start_utc,
            end_utc=end_utc,
            status="ACTIVE",
            booking_uid=str(uuid4()),
            idempotency_key=idempotency_key,
        )

        await self.session.commit()

        return {
            "booking_uid": booking.booking_uid,
            "start_utc": booking.start_utc,
            "end_utc": booking.end_utc,
            "status": booking.status,
            "email_sent": False,
        }
