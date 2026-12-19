from datetime import datetime

from pydantic import BaseModel


class PublicSpecialistProfile(BaseModel):
    first_name: str
    last_name: str
    slug: str
    timezone: str
    min_notice: int


class AvailableSlotsResponse(BaseModel):
    slots: list[datetime]
