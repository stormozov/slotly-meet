from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_specialist, get_db
from app.exceptions import AppException
from app.models.specialist import Specialist
from app.repositories.audit_log import AuditLogRepository
from app.repositories.booking import BookingRepository
from app.schemas.booking import (
    BookingList,
    BookingListItem,
    CancellationResult,
    CancelRequest,
)
from app.schemas.profile import ProfileResponse, ProfileUpdate

router = APIRouter(prefix="/me", tags=["me"])


@router.get("", response_model=ProfileResponse)
async def get_me(
    specialist: Annotated[Specialist, Depends(get_current_specialist)],
):
    user = specialist.user
    return ProfileResponse(
        id=str(user.id),
        email=user.email,
        first_name=user.first_name,
        last_name=user.last_name,
        slug=specialist.slug,
        timezone=specialist.timezone,
        min_notice=specialist.min_notice,
        onboarding_completed=specialist.onboarding_completed,
        subscription_status=specialist.subscription_status,
    )


@router.put("/profile", response_model=ProfileResponse)
async def update_profile(
    data: ProfileUpdate,
    specialist: Annotated[Specialist, Depends(get_current_specialist)],
    session: AsyncSession = Depends(get_db),
):
    user = specialist.user

    try:
        user.first_name = data.first_name
        user.last_name = data.last_name
        specialist.timezone = data.timezone
        specialist.min_notice = data.min_notice

        await session.commit()
        await session.refresh(user)
        await session.refresh(specialist)

        return ProfileResponse(
            id=str(user.id),
            email=user.email,
            first_name=user.first_name,
            last_name=user.last_name,
            slug=specialist.slug,
            timezone=specialist.timezone,
            min_notice=specialist.min_notice,
            onboarding_completed=specialist.onboarding_completed,
            subscription_status=specialist.subscription_status,
        )
    except Exception:
        await session.rollback()
        raise


@router.get("/bookings", response_model=BookingList)
async def get_my_bookings(
    specialist: Annotated[Specialist, Depends(get_current_specialist)],
    session: AsyncSession = Depends(get_db),
    tab: str = Query("upcoming", pattern="^(upcoming|past|cancelled)$"),
):
    repo = BookingRepository(session)
    now = datetime.now(UTC)

    if tab == "upcoming":
        bookings = await repo.get_upcoming(specialist.id, now)
    elif tab == "past":
        bookings = await repo.get_past(specialist.id, now)
    else:
        bookings = await repo.get_cancelled(specialist.id)

    items = [
        BookingListItem(
            id=str(b.id),
            booking_uid=b.booking_uid,
            start_utc=b.start_utc,
            end_utc=b.end_utc,
            status=b.status,
            client_name=b.client.name,
            client_email=b.client.email,
            cancel_reason=b.cancel_reason,
        )
        for b in bookings[:10]
    ]
    return BookingList(items=items)


@router.post("/bookings/{booking_id}/cancel", response_model=CancellationResult)
async def cancel_my_booking(
    booking_id: UUID,
    data: CancelRequest,
    specialist: Annotated[Specialist, Depends(get_current_specialist)],
    session: AsyncSession = Depends(get_db),
):
    repo = BookingRepository(session)
    booking = await repo.get_by_id(booking_id)
    if not booking or booking.specialist_id != specialist.id:
        raise AppException("BOOKING_NOT_FOUND", "Booking not found", 404)

    if booking.status == "CANCELLED":
        raise AppException(
            "BOOKING_ALREADY_CANCELLED",
            "Booking already cancelled",
            409,
            {"booking_id": str(booking_id)},
        )

    now = datetime.now(UTC)
    if now >= booking.start_utc:
        raise AppException(
            "BOOKING_ALREADY_STARTED",
            "Booking has already started",
            409,
        )

    booking.status = "CANCELLED"
    booking.cancel_reason = data.cancel_reason
    await session.commit()

    audit_repo = AuditLogRepository(session)
    await audit_repo.create(
        actor_id=specialist.user_id,
        actor_role="specialist",
        action="CANCEL_BOOKING",
        entity="Booking",
        entity_id=booking.id,
        request_id=str(uuid4()),
    )
    await session.commit()

    return CancellationResult(
        booking_uid=booking.booking_uid,
        status="CANCELLED",
        email_sent=False,
    )
