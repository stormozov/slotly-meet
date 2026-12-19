from datetime import time

import pytest

from app.exceptions import AppException
from app.schemas.schedule import ScheduleRuleIn
from app.services.schedule_validator import check_intervals_overlap


def make_rule(day: int, start: str, end: str) -> ScheduleRuleIn:
    return ScheduleRuleIn(
        day_of_week=day,
        start_local=time.fromisoformat(start),
        end_local=time.fromisoformat(end),
        slot_duration=60,
        buffer_before=0,
        buffer_after=0,
    )


def test_no_overlap_same_day():
    rules = [
        make_rule(1, "09:00:00", "12:00:00"),
        make_rule(1, "13:00:00", "18:00:00"),
    ]
    check_intervals_overlap(rules)


def test_touching_intervals_allowed():
    rules = [
        make_rule(1, "09:00:00", "13:00:00"),
        make_rule(1, "13:00:00", "18:00:00"),
    ]
    check_intervals_overlap(rules)


def test_partial_overlap_rejected():
    rules = [
        make_rule(1, "09:00:00", "14:00:00"),
        make_rule(1, "13:00:00", "18:00:00"),
    ]
    with pytest.raises(AppException) as exc:
        check_intervals_overlap(rules)
    assert exc.value.code == "INTERVALS_OVERLAP"
    assert exc.value.details is not None
    assert exc.value.details["day_of_week"] == 1


def test_full_overlap_rejected():
    rules = [
        make_rule(1, "09:00:00", "18:00:00"),
        make_rule(1, "10:00:00", "12:00:00"),
    ]
    with pytest.raises(AppException) as exc:
        check_intervals_overlap(rules)
    assert exc.value.code == "INTERVALS_OVERLAP"


def test_different_days_no_conflict():
    rules = [
        make_rule(1, "09:00:00", "18:00:00"),
        make_rule(2, "09:00:00", "18:00:00"),
    ]
    check_intervals_overlap(rules)


def test_multiple_overlaps_reports_first():
    rules = [
        make_rule(1, "09:00:00", "14:00:00"),
        make_rule(1, "13:00:00", "16:00:00"),
        make_rule(1, "15:00:00", "18:00:00"),
    ]
    with pytest.raises(AppException):
        check_intervals_overlap(rules)
