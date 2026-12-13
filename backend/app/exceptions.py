from typing import Any


class AppException(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ):
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details
        super().__init__(message)


class SlotTakenError(AppException):
    def __init__(self, slot_start_utc: str):
        super().__init__(
            code="SLOT_TAKEN",
            message="Slot is already taken",
            status_code=409,
            details={"slot_start_utc": slot_start_utc},
        )


class ValidationError(AppException):
    def __init__(self, errors: list[dict]):
        super().__init__(
            code="VALIDATION_ERROR",
            message="Validation failed",
            status_code=400,
            details={"errors": errors},
        )
