from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class BookingCreate(BaseModel):
    start_utc: datetime
    client_name: str = Field(min_length=1, max_length=100)
    client_email: EmailStr
    comment: str | None = Field(default=None, max_length=500)


class BookingResponse(BaseModel):
    booking_uid: str
    start_utc: datetime
    end_utc: datetime
    status: str
    email_sent: bool = False


class BookingDetails(BaseModel):
    booking_uid: str
    specialist_name: str
    start_utc: datetime
    end_utc: datetime
    status: str
    client_name: str
    client_email: str


class BookingListItem(BaseModel):
    id: str
    booking_uid: str
    start_utc: datetime
    end_utc: datetime
    status: str
    client_name: str
    client_email: str
    cancel_reason: str | None = None


class BookingList(BaseModel):
    items: list[BookingListItem]


class CancelRequest(BaseModel):
    cancel_reason: str | None = Field(default=None, max_length=500)


class CancellationResult(BaseModel):
    booking_uid: str
    status: str
    email_sent: bool = False
