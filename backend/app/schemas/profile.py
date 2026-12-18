import zoneinfo

from pydantic import BaseModel, Field, field_validator


class ProfileUpdate(BaseModel):
    first_name: str = Field(min_length=1, max_length=50)
    last_name: str = Field(min_length=1, max_length=50)
    timezone: str
    min_notice: int = Field(ge=0, le=240)

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, v: str) -> str:
        try:
            zoneinfo.ZoneInfo(v)
        except zoneinfo.ZoneInfoNotFoundError:
            raise ValueError("Invalid IANA timezone")
        return v

    @field_validator("first_name", "last_name")
    @classmethod
    def strip_and_validate_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Name cannot be empty")
        return v


class ProfileResponse(BaseModel):
    id: str
    email: str
    first_name: str
    last_name: str
    slug: str
    timezone: str
    min_notice: int
    onboarding_completed: bool
    subscription_status: str
