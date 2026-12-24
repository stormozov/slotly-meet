from datetime import UTC, date, datetime
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_db
from app.exceptions import AppException
from app.repositories.audit_log import AuditLogRepository
from app.repositories.booking import BookingRepository
from app.repositories.specialist import SpecialistRepository
from app.schemas.booking import BookingCreate, BookingDetails, BookingResponse
from app.schemas.public import AvailableSlotsResponse, PublicSpecialistProfile
from app.services.booking import BookingService
from app.services.slot_generator import SlotGenerator

router = APIRouter(prefix="/public", tags=["public"])


@router.get("/specialists/{slug}", response_model=PublicSpecialistProfile)
async def get_specialist_profile(
    slug: str,
    session: AsyncSession = Depends(get_db),
):
    repo = SpecialistRepository(session)
    specialist = await repo.get_by_slug(slug)
    if not specialist:
        raise AppException("SPECIALIST_NOT_FOUND", "Specialist not found", 404)

    user = specialist.user
    return PublicSpecialistProfile(
        first_name=user.first_name,
        last_name=user.last_name,
        slug=specialist.slug,
        timezone=specialist.timezone,
        min_notice=specialist.min_notice,
    )


@router.get("/specialists/{slug}/slots", response_model=AvailableSlotsResponse)
async def get_available_slots(
    slug: str,
    start_date: date = Query(...),
    end_date: date = Query(...),
    session: AsyncSession = Depends(get_db),
):
    if (end_date - start_date).days > 31:
        raise AppException(
            "DATE_RANGE_TOO_LARGE",
            "Date range too large",
            422,
            {"max_days": 31, "requested_days": (end_date - start_date).days},
        )

    repo = SpecialistRepository(session)
    specialist = await repo.get_by_slug(slug)
    if not specialist:
        raise AppException("SPECIALIST_NOT_FOUND", "Specialist not found", 404)

    generator = SlotGenerator(session)
    slots = await generator.generate(specialist, start_date, end_date)
    return AvailableSlotsResponse(slots=slots)


@router.post(
    "/specialists/{slug}/bookings",
    response_model=BookingResponse,
)
async def create_booking(
    slug: str,
    data: BookingCreate,
    background_tasks: BackgroundTasks,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    session: AsyncSession = Depends(get_db),
):
    try:
        UUID(idempotency_key)
    except ValueError:
        raise AppException(
            "INVALID_IDEMPOTENCY_KEY",
            "Invalid idempotency key format",
            400,
        )

    repo = SpecialistRepository(session)
    specialist = await repo.get_by_slug(slug)
    if not specialist:
        raise AppException("SPECIALIST_NOT_FOUND", "Specialist not found", 404)

    service = BookingService(session)
    return await service.create_booking(
        specialist, data, idempotency_key, background_tasks
    )


@router.get("/bookings/{booking_uid}", response_model=BookingDetails)
async def get_booking_details(
    booking_uid: str,
    session: AsyncSession = Depends(get_db),
):
    repo = BookingRepository(session)
    booking = await repo.get_by_booking_uid(booking_uid)
    if not booking:
        raise AppException("BOOKING_NOT_FOUND", "Booking not found", 404)

    specialist = booking.specialist
    user = specialist.user
    client = booking.client

    return BookingDetails(
        booking_uid=booking.booking_uid,
        specialist_name=f"{user.first_name} {user.last_name}",
        start_utc=booking.start_utc,
        end_utc=booking.end_utc,
        status=booking.status,
        client_name=client.name,
        client_email=client.email,
    )


@router.post("/bookings/{booking_uid}/cancel")
async def cancel_booking(
    booking_uid: str,
    session: AsyncSession = Depends(get_db),
):
    repo = BookingRepository(session)
    booking = await repo.get_by_booking_uid(booking_uid)
    if not booking:
        raise AppException("BOOKING_NOT_FOUND", "Booking not found", 404)

    if booking.status == "CANCELLED":
        raise AppException(
            "BOOKING_ALREADY_CANCELLED",
            "Booking already cancelled",
            409,
            {"booking_uid": booking_uid},
        )

    now = datetime.now(UTC)
    if now >= booking.start_utc:
        raise AppException(
            "BOOKING_ALREADY_STARTED",
            "Booking has already started",
            409,
        )

    booking.status = "CANCELLED"
    await session.commit()

    audit_repo = AuditLogRepository(session)
    await audit_repo.create(
        actor_id=None,
        actor_role="client",
        action="CANCEL_BOOKING",
        entity="Booking",
        entity_id=booking.id,
        request_id=str(uuid4()),
    )
    await session.commit()

    return {"status": "cancelled", "booking_uid": booking_uid}
