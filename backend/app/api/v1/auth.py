from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_db
from app.exceptions import AppException
from app.schemas.auth import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
)
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201, response_model=TokenResponse)
async def register(
    data: RegisterRequest,
    session: AsyncSession = Depends(get_db),
):
    service = AuthService(session)
    return await service.register(
        email=data.email,
        password=data.password,
        first_name=data.first_name,
        last_name=data.last_name,
        slug=data.slug,
        timezone=data.timezone or "Europe/Moscow",
    )


@router.post("/login")
async def login(
    data: LoginRequest,
    session: AsyncSession = Depends(get_db),
):
    service = AuthService(session)
    try:
        result = await service.login(data.email, data.password)
        return result
    except AppException as e:
        if e.code == "TOO_MANY_REQUESTS":
            retry_after = 900
            if e.details and "retry_after" in e.details:
                retry_after = e.details["retry_after"]
            return JSONResponse(
                status_code=429,
                content={
                    "code": e.code,
                    "message": e.message,
                    "details": e.details or {},
                },
                headers={"Retry-After": str(retry_after)},
            )
        raise


@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    data: RefreshRequest,
    session: AsyncSession = Depends(get_db),
):
    service = AuthService(session)
    return await service.refresh(data.refresh_token)


@router.post("/logout", status_code=204)
async def logout(
    data: RefreshRequest,
    session: AsyncSession = Depends(get_db),
):
    service = AuthService(session)
    await service.logout(data.refresh_token)
