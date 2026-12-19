from datetime import date, timedelta

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_specialist_profile(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "pub@test.com",
            "password": "Password123",
            "first_name": "Ivan",
            "last_name": "Petrov",
            "slug": "ivan-pub",
        },
    )

    response = await client.get("/api/v1/public/specialists/ivan-pub")
    assert response.status_code == 200
    data = response.json()
    assert data["slug"] == "ivan-pub"
    assert data["first_name"] == "Ivan"
    assert "email" not in data


@pytest.mark.asyncio
async def test_specialist_not_found(client: AsyncClient):
    response = await client.get("/api/v1/public/specialists/nonexistent")
    assert response.status_code == 404
    assert response.json()["code"] == "SPECIALIST_NOT_FOUND"


@pytest.mark.asyncio
async def test_slots_date_range_too_large(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "slots@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "slots-slug",
        },
    )

    start = date.today()
    end = start + timedelta(days=32)
    response = await client.get(
        f"/api/v1/public/specialists/slots-slug/slots?start_date={start}&end_date={end}"
    )
    assert response.status_code == 422
    assert response.json()["code"] == "DATE_RANGE_TOO_LARGE"


@pytest.mark.asyncio
async def test_get_slots_success(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "slots2@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "slots2",
        },
    )
    reg = await client.post(
        "/api/v1/auth/login",
        json={"email": "slots2@test.com", "password": "Password123"},
    )
    token = reg.json()["access_token"]
    await client.put(
        "/api/v1/me/schedule/rules",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "rules": [
                {
                    "day_of_week": 1,
                    "start_local": "10:00:00",
                    "end_local": "12:00:00",
                    "slot_duration": 60,
                    "buffer_before": 0,
                    "buffer_after": 0,
                }
            ]
        },
    )

    start = date.today()
    end = start + timedelta(days=7)
    response = await client.get(
        f"/api/v1/public/specialists/slots2/slots?start_date={start}&end_date={end}"
    )
    assert response.status_code == 200
    assert "slots" in response.json()
