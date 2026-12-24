from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from uuid import uuid4

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_booking_queues_email(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "email@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "email-slug",
        },
    )

    start = datetime.now(UTC) + timedelta(days=1)
    with patch("app.services.email.email_service.send_booking_confirmation"):
        response = await client.post(
            "/api/v1/public/specialists/email-slug/bookings",
            headers={"Idempotency-Key": str(uuid4())},
            json={
                "start_utc": start.isoformat(),
                "client_name": "Client",
                "client_email": "c@test.com",
            },
        )
        assert response.status_code == 200
        assert response.json()["email_sent"] is True


@pytest.mark.asyncio
async def test_email_failure_does_not_rollback(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "fail@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "fail-slug",
        },
    )

    start = datetime.now(UTC) + timedelta(days=1)
    with patch("app.services.email.email_service._send", return_value=False):
        response = await client.post(
            "/api/v1/public/specialists/fail-slug/bookings",
            headers={"Idempotency-Key": str(uuid4())},
            json={
                "start_utc": start.isoformat(),
                "client_name": "Client",
                "client_email": "c@test.com",
            },
        )
        assert response.status_code == 200
        assert "booking_uid" in response.json()
