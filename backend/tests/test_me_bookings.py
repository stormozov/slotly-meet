from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_bookings_upcoming(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "mebook@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "mebook-slug",
        },
    )
    token = reg.json()["access_token"]

    start = datetime.now(UTC) + timedelta(days=1)
    await client.post(
        "/api/v1/public/specialists/mebook-slug/bookings",
        headers={"Idempotency-Key": str(uuid4())},
        json={
            "start_utc": start.isoformat(),
            "client_name": "Client",
            "client_email": "c@test.com",
        },
    )

    response = await client.get(
        "/api/v1/me/bookings?tab=upcoming",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) >= 1
    assert data["items"][0]["status"] == "ACTIVE"


@pytest.mark.asyncio
async def test_cancel_booking_by_specialist(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "mecancel@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "mecancel",
        },
    )
    token = reg.json()["access_token"]

    start = datetime.now(UTC) + timedelta(days=1)
    create_resp = await client.post(
        "/api/v1/public/specialists/mecancel/bookings",
        headers={"Idempotency-Key": str(uuid4())},
        json={
            "start_utc": start.isoformat(),
            "client_name": "Client",
            "client_email": "c@test.com",
        },
    )
    booking_id = create_resp.json().get("id") or create_resp.json()["booking_uid"]

    list_resp = await client.get(
        "/api/v1/me/bookings?tab=upcoming",
        headers={"Authorization": f"Bearer {token}"},
    )
    booking_id = list_resp.json()["items"][0]["id"]

    response = await client.post(
        f"/api/v1/me/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {token}"},
        json={"cancel_reason": "Client requested"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"


@pytest.mark.asyncio
async def test_cancel_foreign_booking(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "foreign@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "foreign-slug",
        },
    )
    token = reg.json()["access_token"]

    response = await client.post(
        f"/api/v1/me/bookings/{uuid4()}/cancel",
        headers={"Authorization": f"Bearer {token}"},
        json={},
    )
    assert response.status_code == 404
    assert response.json()["code"] == "BOOKING_NOT_FOUND"
