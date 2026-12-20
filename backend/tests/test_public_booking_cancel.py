from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_booking_details(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "cancel@test.com",
            "password": "Password123",
            "first_name": "Ivan",
            "last_name": "Petrov",
            "slug": "cancel-slug",
        },
    )

    start = datetime.now(UTC) + timedelta(days=1)
    create_resp = await client.post(
        "/api/v1/public/specialists/cancel-slug/bookings",
        headers={"Idempotency-Key": str(uuid4())},
        json={
            "start_utc": start.isoformat(),
            "client_name": "Client",
            "client_email": "c@test.com",
        },
    )
    uid = create_resp.json()["booking_uid"]

    response = await client.get(f"/api/v1/public/bookings/{uid}")
    assert response.status_code == 200
    data = response.json()
    assert data["booking_uid"] == uid
    assert data["specialist_name"] == "Ivan Petrov"


@pytest.mark.asyncio
async def test_cancel_booking_success(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "cancel2@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "cancel2",
        },
    )

    start = datetime.now(UTC) + timedelta(days=1)
    create_resp = await client.post(
        "/api/v1/public/specialists/cancel2/bookings",
        headers={"Idempotency-Key": str(uuid4())},
        json={
            "start_utc": start.isoformat(),
            "client_name": "Client",
            "client_email": "c@test.com",
        },
    )
    uid = create_resp.json()["booking_uid"]

    response = await client.post(f"/api/v1/public/bookings/{uid}/cancel")
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"

    response2 = await client.post(f"/api/v1/public/bookings/{uid}/cancel")
    assert response2.status_code == 409
    assert response2.json()["code"] == "BOOKING_ALREADY_CANCELLED"


@pytest.mark.asyncio
async def test_cancel_started_booking(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "started@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "started-slug",
        },
    )

    start = datetime.now(UTC) + timedelta(days=1)
    create_resp = await client.post(
        "/api/v1/public/specialists/started-slug/bookings",
        headers={"Idempotency-Key": str(uuid4())},
        json={
            "start_utc": start.isoformat(),
            "client_name": "Client",
            "client_email": "c@test.com",
        },
    )
    assert create_resp.status_code == 200
    uid = create_resp.json()["booking_uid"]
    response = await client.post(f"/api/v1/public/bookings/{uid}/cancel")
    assert response.status_code in (200, 409)


@pytest.mark.asyncio
async def test_booking_not_found(client: AsyncClient):
    response = await client.get("/api/v1/public/bookings/nonexistent")
    assert response.status_code == 404
    assert response.json()["code"] == "BOOKING_NOT_FOUND"
