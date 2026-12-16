import uuid
from datetime import UTC, datetime, time, timedelta

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import AppException
from app.repositories.audit_log import AuditLogRepository
from app.repositories.booking import BookingRepository
from app.repositories.client import ClientRepository
from app.repositories.refresh_token import RefreshTokenRepository
from app.repositories.schedule import (
    ScheduleRuleRepository,
)
from app.repositories.specialist import SpecialistRepository
from app.repositories.user import UserRepository


@pytest.mark.asyncio
async def test_user_create_get_by_email(session: AsyncSession):
    repo = UserRepository(session)
    user = await repo.create(
        email="user@test.com",
        password_hash="hash",
        first_name="Ivan",
        last_name="Petrov",
    )
    fetched = await repo.get_by_email("user@test.com")
    assert fetched is not None
    assert fetched.id == user.id


@pytest.mark.asyncio
async def test_specialist_slug_unique(session: AsyncSession):
    user_repo = UserRepository(session)
    spec_repo = SpecialistRepository(session)

    user = await user_repo.create(
        email="spec@test.com",
        password_hash="hash",
        first_name="Spec",
        last_name="User",
    )
    await spec_repo.create(user_id=user.id, slug="my-slug", timezone="Europe/Moscow")

    assert not await spec_repo.is_slug_available("my-slug")
    assert await spec_repo.is_slug_available("other-slug")


@pytest.mark.asyncio
async def test_booking_exclude_overlap(session: AsyncSession):
    user_repo = UserRepository(session)
    spec_repo = SpecialistRepository(session)
    client_repo = ClientRepository(session)
    booking_repo = BookingRepository(session)

    user = await user_repo.create(
        email="s@test.com",
        password_hash="h",
        first_name="S",
        last_name="U",
    )
    specialist = await spec_repo.create(user_id=user.id, slug="slug", timezone="UTC")
    client = await client_repo.create(name="C", email="c@test.com")

    start = datetime.now(UTC)
    end = start + timedelta(hours=1)

    await booking_repo.create_safe(
        specialist_id=specialist.id,
        client_id=client.id,
        start_utc=start,
        end_utc=end,
        booking_uid=str(uuid.uuid4()),
        status="ACTIVE",
    )

    with pytest.raises(AppException) as exc:
        await booking_repo.create_safe(
            specialist_id=specialist.id,
            client_id=client.id,
            start_utc=start + timedelta(minutes=30),
            end_utc=end + timedelta(minutes=30),
            booking_uid=str(uuid.uuid4()),
            status="ACTIVE",
        )
    assert exc.value.code == "SLOT_TAKEN"


@pytest.mark.asyncio
async def test_schedule_rule_replace(session: AsyncSession):
    user_repo = UserRepository(session)
    spec_repo = SpecialistRepository(session)
    rule_repo = ScheduleRuleRepository(session)

    user = await user_repo.create(
        email="sr@test.com", password_hash="h", first_name="A", last_name="B"
    )
    specialist = await spec_repo.create(user_id=user.id, slug="sr-slug", timezone="UTC")

    await rule_repo.replace_for_specialist(
        specialist.id,
        [
            {
                "day_of_week": 1,
                "start_local": time(9, 0),
                "end_local": time(18, 0),
                "slot_duration": 60,
            }
        ],
    )
    rules = await rule_repo.get_by_specialist_and_day(specialist.id, 1)
    assert len(rules) == 1


@pytest.mark.asyncio
async def test_refresh_token_revoke(session: AsyncSession):
    user_repo = UserRepository(session)
    token_repo = RefreshTokenRepository(session)

    user = await user_repo.create(
        email="rt@test.com", password_hash="h", first_name="T", last_name="U"
    )
    token = await token_repo.create(
        user_id=user.id,
        token_hash="abc123",
        expires_at=datetime.now(UTC) + timedelta(days=7),
    )
    await token_repo.revoke(token)
    active = await token_repo.get_active_by_hash("abc123")
    assert active is None


@pytest.mark.asyncio
async def test_audit_log_create(session: AsyncSession):
    repo = AuditLogRepository(session)
    log = await repo.log(
        actor_role="specialist",
        action="login",
        entity="user",
        entity_id=uuid.uuid4(),
        request_id="req-1",
    )
    assert log.id is not None
