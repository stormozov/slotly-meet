from datetime import date, time

from pydantic import BaseModel, Field, field_validator


class ScheduleRuleIn(BaseModel):
    day_of_week: int = Field(ge=1, le=7)
    start_local: time
    end_local: time
    slot_duration: int = Field(ge=15, le=240)
    buffer_before: int = Field(ge=0, le=60)
    buffer_after: int = Field(ge=0, le=60)

    @field_validator("slot_duration")
    @classmethod
    def validate_slot_duration(cls, v: int) -> int:
        if v % 15 != 0:
            raise ValueError("slot_duration must be multiple of 15")
        return v

    @field_validator("buffer_before", "buffer_after")
    @classmethod
    def validate_buffer(cls, v: int) -> int:
        if v % 5 != 0:
            raise ValueError("buffer must be multiple of 5")
        return v

    @field_validator("end_local")
    @classmethod
    def end_after_start(cls, v: time, info) -> time:
        start = info.data.get("start_local")
        if start and v <= start:
            raise ValueError("end_local must be after start_local")
        return v


class ScheduleUpdate(BaseModel):
    rules: list[ScheduleRuleIn]


class ScheduleRuleOut(ScheduleRuleIn):
    id: str


class ScheduleExceptionIn(BaseModel):
    exception_date: date
    is_blocked: bool = True
    start_local: time | None = None
    end_local: time | None = None

    @field_validator("end_local")
    @classmethod
    def end_after_start(cls, v: time | None, info) -> time | None:
        if v is None:
            return v
        start = info.data.get("start_local")
        if start and v <= start:
            raise ValueError("end_local must be after start_local")
        return v


class ScheduleExceptionOut(ScheduleExceptionIn):
    id: str
