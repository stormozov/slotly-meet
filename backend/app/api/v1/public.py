from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_db
from app.exceptions import AppException
from app.repositories.specialist import SpecialistRepository
from app.schemas.booking import BookingCreate, BookingResponse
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
    return await service.create_booking(specialist, data, idempotency_key)
