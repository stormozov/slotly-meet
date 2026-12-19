from datetime import date, timedelta

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_blocked_exception(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "ex@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "ex-slug",
        },
    )
    token = reg.json()["access_token"]

    future = (date.today() + timedelta(days=10)).isoformat()

    response = await client.put(
        "/api/v1/me/schedule/exceptions",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "exception_date": future,
            "is_blocked": True,
        },
    )
    assert response.status_code == 200

    get_resp = await client.get(
        "/api/v1/me/schedule/exceptions",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_resp.status_code == 200
    data = get_resp.json()
    assert len(data) == 1
    assert data[0]["is_blocked"] is True


@pytest.mark.asyncio
async def test_exception_past_date_rejected(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "past@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "past-slug",
        },
    )
    token = reg.json()["access_token"]

    past = (date.today() - timedelta(days=1)).isoformat()

    response = await client.put(
        "/api/v1/me/schedule/exceptions",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "exception_date": past,
            "is_blocked": True,
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_exception_beyond_90_days(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "far@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "far-slug",
        },
    )
    token = reg.json()["access_token"]

    far = (date.today() + timedelta(days=91)).isoformat()

    response = await client.put(
        "/api/v1/me/schedule/exceptions",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "exception_date": far,
            "is_blocked": True,
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_custom_interval_exception(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "custom@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "custom-slug",
        },
    )
    token = reg.json()["access_token"]
    future = (date.today() + timedelta(days=5)).isoformat()
    response = await client.put(
        "/api/v1/me/schedule/exceptions",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "exception_date": future,
            "is_blocked": False,
            "start_local": "10:00:00",
            "end_local": "14:00:00",
        },
    )
    assert response.status_code == 200
