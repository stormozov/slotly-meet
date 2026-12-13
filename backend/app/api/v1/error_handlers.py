import logging
import uuid
from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError as PydanticValidationError
from sqlalchemy.exc import IntegrityError

from app.exceptions import AppException

logger = logging.getLogger(__name__)


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    content: dict[str, Any] = {"code": exc.code, "message": exc.message}
    if exc.details is not None:
        content["details"] = exc.details
    return JSONResponse(status_code=exc.status_code, content=content)


async def pydantic_validation_handler(
    request: Request, exc: PydanticValidationError
) -> JSONResponse:
    errors = [
        {
            "field": ".".join(str(loc) for loc in err["loc"]),
            "reason": err["type"],
        }
        for err in exc.errors()
    ]
    return JSONResponse(
        status_code=400,
        content={
            "code": "VALIDATION_ERROR",
            "message": "Validation failed",
            "details": {"errors": errors},
        },
    )


async def integrity_error_handler(
    request: Request, exc: IntegrityError
) -> JSONResponse:
    error_str = str(exc.orig).lower() if exc.orig else ""
    if "exclusion" in error_str or "overlap" in error_str:
        return JSONResponse(
            status_code=409,
            content={
                "code": "SLOT_TAKEN",
                "message": "Slot is already taken",
                "details": {"slot_start_utc": None},
            },
        )
    if "unique" in error_str:
        if "email" in error_str:
            return JSONResponse(
                status_code=409,
                content={"code": "EMAIL_TAKEN", "message": "Email already taken"},
            )
        if "slug" in error_str:
            return JSONResponse(
                status_code=409,
                content={"code": "SLUG_TAKEN", "message": "Slug already taken"},
            )
    return JSONResponse(
        status_code=500,
        content={"code": "INTERNAL_ERROR", "message": "Database error"},
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    request_id = str(uuid.uuid4())
    logger.exception("Unhandled exception", extra={"request_id": request_id})
    return JSONResponse(
        status_code=500,
        content={
            "code": "INTERNAL_ERROR",
            "message": "Internal server error",
            "details": {"request_id": request_id},
        },
    )
