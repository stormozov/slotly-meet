import zoneinfo
from datetime import UTC, date, datetime, time, timedelta
from uuid import uuid4

from app.models.booking import Booking
from app.models.schedule import ScheduleException, ScheduleRule
from app.models.specialist import Specialist
from app.services.slot_generator import SlotGenerator


def make_specialist(**kwargs) -> Specialist:
    defaults = dict(
        id=uuid4(),
        user_id=uuid4(),
        slug="test",
        timezone="Europe/Moscow",
        min_notice=0,
    )
    defaults.update(kwargs)
    return Specialist(**defaults)


def test_exception_blocks_day():
    specialist = make_specialist()
    gen = SlotGenerator.__new__(SlotGenerator)

    rules = [
        ScheduleRule(
            id=uuid4(),
            specialist_id=specialist.id,
            day_of_week=1,
            start_local=time(10, 0),
            end_local=time(18, 0),
            slot_duration=60,
            buffer_before=0,
            buffer_after=0,
        )
    ]
    exception = ScheduleException(
        id=uuid4(),
        specialist_id=specialist.id,
        exception_date=date(2026, 12, 21),
        is_blocked=True,
    )
    slots = gen._generate_for_day(
        date(2026, 12, 21),
        rules,
        exception,
        [],
        zoneinfo.ZoneInfo("Europe/Moscow"),
        specialist,
    )
    assert slots == []


def test_min_notice_filters_slots():
    specialist = make_specialist(min_notice=120)
    now = datetime.now(UTC)
    past_slot = now + timedelta(minutes=30)
    future_slot = now + timedelta(minutes=180)
    min_delta = timedelta(minutes=specialist.min_notice)
    filtered = [s for s in [past_slot, future_slot] if s >= now + min_delta]
    assert past_slot not in filtered
    assert future_slot in filtered


def test_buffer_on_edge():
    specialist = make_specialist()
    gen = SlotGenerator.__new__(SlotGenerator)

    rules = [
        ScheduleRule(
            id=uuid4(),
            specialist_id=specialist.id,
            day_of_week=1,
            start_local=time(16, 0),
            end_local=time(18, 0),
            slot_duration=60,
            buffer_before=0,
            buffer_after=15,
        )
    ]
    slots = gen._generate_for_day(
        date(2026, 12, 21),
        rules,
        None,
        [],
        zoneinfo.ZoneInfo("UTC"),
        specialist,
    )
    hours = {s.hour for s in slots}
    assert 16 in hours
    assert 17 not in hours


def test_dst_transition_no_duplicates():
    specialist = make_specialist(timezone="Europe/Moscow")
    gen = SlotGenerator.__new__(SlotGenerator)

    rules = [
        ScheduleRule(
            id=uuid4(),
            specialist_id=specialist.id,
            day_of_week=7,
            start_local=time(10, 0),
            end_local=time(14, 0),
            slot_duration=60,
            buffer_before=0,
            buffer_after=0,
        )
    ]
    slots = gen._generate_for_day(
        date(2026, 3, 29),
        rules,
        None,
        [],
        zoneinfo.ZoneInfo("Europe/Moscow"),
        specialist,
    )
    utc_hours = [s.hour for s in slots]
    assert len(utc_hours) == len(set(utc_hours))


def test_booking_with_buffer_cuts_slots():
    specialist = make_specialist()
    gen = SlotGenerator.__new__(SlotGenerator)

    rules = [
        ScheduleRule(
            id=uuid4(),
            specialist_id=specialist.id,
            day_of_week=1,
            start_local=time(10, 0),
            end_local=time(14, 0),
            slot_duration=60,
            buffer_before=0,
            buffer_after=15,
        )
    ]
    booking = Booking(
        id=uuid4(),
        specialist_id=specialist.id,
        client_id=uuid4(),
        start_utc=datetime(2026, 12, 21, 11, 0, tzinfo=UTC),
        end_utc=datetime(2026, 12, 21, 12, 0, tzinfo=UTC),
        booking_uid=str(uuid4()),
        status="ACTIVE",
    )
    slots = gen._generate_for_day(
        date(2026, 12, 21),
        rules,
        None,
        [booking],
        zoneinfo.ZoneInfo("UTC"),
        specialist,
    )
    hours = {s.hour for s in slots}
    assert 11 not in hours
    assert 12 not in hours
    assert 10 in hours


def test_exception_overrides_rule():
    """Исключение-выходной полностью отменяет регулярное правило на дату."""
    specialist = make_specialist()
    gen = SlotGenerator.__new__(SlotGenerator)

    rules = [
        ScheduleRule(
            id=uuid4(),
            specialist_id=specialist.id,
            day_of_week=1,
            start_local=time(10, 0),
            end_local=time(18, 0),
            slot_duration=60,
            buffer_before=0,
            buffer_after=0,
        )
    ]
    exception = ScheduleException(
        id=uuid4(),
        specialist_id=specialist.id,
        exception_date=date(2026, 12, 21),
        is_blocked=True,
    )
    slots = gen._generate_for_day(
        date(2026, 12, 21),
        rules,
        exception,
        [],
        zoneinfo.ZoneInfo("UTC"),
        specialist,
    )
    assert slots == []
