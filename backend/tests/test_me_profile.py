import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_me(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "profile@test.com",
            "password": "Password123",
            "first_name": "Ivan",
            "last_name": "Petrov",
            "slug": "ivan-p",
        },
    )
    token = reg.json()["access_token"]

    response = await client.get(
        "/api/v1/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "profile@test.com"
    assert data["slug"] == "ivan-p"


@pytest.mark.asyncio
async def test_update_profile_success(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "update@test.com",
            "password": "Password123",
            "first_name": "Old",
            "last_name": "Name",
            "slug": "old-slug",
        },
    )
    token = reg.json()["access_token"]

    response = await client.put(
        "/api/v1/me/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "first_name": "New",
            "last_name": "Name",
            "timezone": "Europe/Moscow",
            "min_notice": 60,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["first_name"] == "New"
    assert data["min_notice"] == 60
    assert data["slug"] == "old-slug"


@pytest.mark.asyncio
async def test_update_profile_invalid_timezone(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "tz@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "tz-slug",
        },
    )
    token = reg.json()["access_token"]

    response = await client.put(
        "/api/v1/me/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "first_name": "A",
            "last_name": "B",
            "timezone": "Invalid/Zone",
            "min_notice": 0,
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_update_profile_min_notice_bounds(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "notice@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "notice-slug",
        },
    )
    token = reg.json()["access_token"]

    r1 = await client.put(
        "/api/v1/me/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "first_name": "A",
            "last_name": "B",
            "timezone": "UTC",
            "min_notice": 0,
        },
    )
    assert r1.status_code == 200

    r2 = await client.put(
        "/api/v1/me/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "first_name": "A",
            "last_name": "B",
            "timezone": "UTC",
            "min_notice": 240,
        },
    )
    assert r2.status_code == 200

    r3 = await client.put(
        "/api/v1/me/profile",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "first_name": "A",
            "last_name": "B",
            "timezone": "UTC",
            "min_notice": 241,
        },
    )
    assert r3.status_code == 422
