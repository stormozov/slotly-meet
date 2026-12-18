from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_specialist, get_db
from app.models.specialist import Specialist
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
