import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_update_and_get_rules(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "sched@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "sched-slug",
        },
    )
    token = reg.json()["access_token"]

    response = await client.put(
        "/api/v1/me/schedule/rules",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "rules": [
                {
                    "day_of_week": 1,
                    "start_local": "09:00:00",
                    "end_local": "18:00:00",
                    "slot_duration": 60,
                    "buffer_before": 0,
                    "buffer_after": 0,
                }
            ]
        },
    )
    assert response.status_code == 200

    get_resp = await client.get(
        "/api/v1/me/schedule/rules",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert get_resp.status_code == 200
    assert len(get_resp.json()) == 1


@pytest.mark.asyncio
async def test_empty_schedule_rejected(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "empty@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "empty-slug",
        },
    )
    token = reg.json()["access_token"]

    response = await client.put(
        "/api/v1/me/schedule/rules",
        headers={"Authorization": f"Bearer {token}"},
        json={"rules": []},
    )
    assert response.status_code == 422
    assert response.json()["code"] == "EMPTY_SCHEDULE"


@pytest.mark.asyncio
async def test_intervals_overlap_rejected(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "overlap@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "overlap-slug",
        },
    )
    token = reg.json()["access_token"]
    response = await client.put(
        "/api/v1/me/schedule/rules",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "rules": [
                {
                    "day_of_week": 1,
                    "start_local": "09:00:00",
                    "end_local": "14:00:00",
                    "slot_duration": 60,
                    "buffer_before": 0,
                    "buffer_after": 0,
                },
                {
                    "day_of_week": 1,
                    "start_local": "13:00:00",
                    "end_local": "18:00:00",
                    "slot_duration": 60,
                    "buffer_before": 0,
                    "buffer_after": 0,
                },
            ]
        },
    )
    assert response.status_code == 422
    assert response.json()["code"] == "INTERVALS_OVERLAP"


@pytest.mark.asyncio
async def test_buffer_exceeds_interval(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "buffer@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "buffer-slug",
        },
    )
    token = reg.json()["access_token"]
    response = await client.put(
        "/api/v1/me/schedule/rules",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "rules": [
                {
                    "day_of_week": 1,
                    "start_local": "10:00:00",
                    "end_local": "11:00:00",
                    "slot_duration": 60,
                    "buffer_before": 15,
                    "buffer_after": 15,
                }
            ]
        },
    )
    assert response.status_code == 422
    assert response.json()["code"] == "BUFFER_EXCEEDS_INTERVAL"
