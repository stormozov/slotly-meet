import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_me_without_token(client: AsyncClient):
    response = await client.get("/api/v1/me")
    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"


@pytest.mark.asyncio
async def test_me_with_invalid_token(client: AsyncClient):
    response = await client.get(
        "/api/v1/me",
        headers={"Authorization": "Bearer invalid-token"},
    )
    assert response.status_code == 401
    assert response.json()["code"] == "UNAUTHORIZED"


@pytest.mark.asyncio
async def test_me_with_valid_token(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "me@test.com",
            "password": "password123",
            "first_name": "Me",
            "last_name": "User",
            "slug": "me-user",
        },
    )
    access_token = reg.json()["access_token"]

    response = await client.get(
        "/api/v1/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "me@test.com"


@pytest.mark.asyncio
async def test_auth_endpoints_do_not_require_token(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "no@test.com", "password": "wrong"},
    )
    assert response.status_code == 401
    assert response.json()["code"] == "INVALID_CREDENTIALS"
