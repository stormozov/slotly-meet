from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError

from app.api.v1.auth import router as auth_router
from app.api.v1.error_handlers import (
    app_exception_handler,
    generic_exception_handler,
    integrity_error_handler,
    pydantic_validation_handler,
)
from app.api.v1.health import router as health_router
from app.api.v1.me import router as me_router
from app.api.v1.public import router as public_router
from app.api.v1.schedule import router as schedule_router
from app.exceptions import AppException

app = FastAPI(title="Slotly Meet API")

app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(me_router, prefix="/api/v1")
app.include_router(schedule_router, prefix="/api/v1")
app.include_router(public_router, prefix="/api/v1")

app.add_exception_handler(AppException, app_exception_handler)  # type: ignore[arg-type]
app.add_exception_handler(RequestValidationError, pydantic_validation_handler)  # type: ignore[arg-type]
app.add_exception_handler(IntegrityError, integrity_error_handler)  # type: ignore[arg-type]
app.add_exception_handler(Exception, generic_exception_handler)
