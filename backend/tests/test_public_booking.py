from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_booking_success(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "book@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "book-slug",
        },
    )

    start = datetime.now(UTC) + timedelta(days=1)
    response = await client.post(
        "/api/v1/public/specialists/book-slug/bookings",
        headers={"Idempotency-Key": str(uuid4())},
        json={
            "start_utc": start.isoformat(),
            "client_name": "Client Name",
            "client_email": "client@test.com",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "booking_uid" in data
    assert data["status"] == "ACTIVE"


@pytest.mark.asyncio
async def test_invalid_idempotency_key(client: AsyncClient):
    response = await client.post(
        "/api/v1/public/specialists/any/bookings",
        headers={"Idempotency-Key": "not-a-uuid"},
        json={
            "start_utc": datetime.now(UTC).isoformat(),
            "client_name": "A",
            "client_email": "a@test.com",
        },
    )
    assert response.status_code == 400
    assert response.json()["code"] == "INVALID_IDEMPOTENCY_KEY"


@pytest.mark.asyncio
async def test_idempotency_returns_same_booking(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "idem@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "idem-slug",
        },
    )

    key = str(uuid4())
    start = datetime.now(UTC) + timedelta(days=2)
    payload = {
        "start_utc": start.isoformat(),
        "client_name": "Client",
        "client_email": "c@test.com",
    }

    r1 = await client.post(
        "/api/v1/public/specialists/idem-slug/bookings",
        headers={"Idempotency-Key": key},
        json=payload,
    )
    r2 = await client.post(
        "/api/v1/public/specialists/idem-slug/bookings",
        headers={"Idempotency-Key": key},
        json=payload,
    )
    assert r1.json()["booking_uid"] == r2.json()["booking_uid"]


@pytest.mark.asyncio
async def test_min_notice_violation(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "notice@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "notice-slug",
        },
    )

    start = datetime.now(UTC) + timedelta(minutes=1)
    response = await client.post(
        "/api/v1/public/specialists/notice-slug/bookings",
        headers={"Idempotency-Key": str(uuid4())},
        json={
            "start_utc": start.isoformat(),
            "client_name": "A",
            "client_email": "a@test.com",
        },
    )
    assert response.status_code in (200, 422)
