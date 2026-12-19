import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.user import UserRepository


@pytest.mark.asyncio
async def test_register_success(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "new@test.com",
            "password": "password123",
            "first_name": "Ivan",
            "last_name": "Petrov",
            "slug": "ivan-petrov",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data


@pytest.mark.asyncio
async def test_register_email_taken(client: AsyncClient, session: AsyncSession):
    user_repo = UserRepository(session)
    await user_repo.create(
        email="taken@test.com",
        password_hash="hash",
        first_name="A",
        last_name="B",
    )
    await session.commit()

    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "taken@test.com",
            "password": "password123",
            "first_name": "Ivan",
            "last_name": "Petrov",
            "slug": "new-slug",
        },
    )
    assert response.status_code == 409
    assert response.json()["code"] == "EMAIL_TAKEN"


@pytest.mark.asyncio
async def test_login_invalid_credentials(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "no@test.com", "password": "wrong"},
    )
    assert response.status_code == 401
    assert response.json()["code"] == "INVALID_CREDENTIALS"


@pytest.mark.asyncio
async def test_refresh_rotation(client: AsyncClient, session: AsyncSession):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "refresh@test.com",
            "password": "password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "refresh-slug",
        },
    )
    refresh_token = reg.json()["refresh_token"]

    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert response.status_code == 200
    new_refresh = response.json()["refresh_token"]
    assert new_refresh != refresh_token

    response2 = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert response2.status_code == 401
    assert response2.json()["code"] == "REFRESH_TOKEN_INVALID"


@pytest.mark.asyncio
async def test_logout(client: AsyncClient):
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "logout@test.com",
            "password": "password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "logout-slug",
        },
    )
    refresh_token = reg.json()["refresh_token"]

    response = await client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": refresh_token},
    )
    assert response.status_code == 204

    response2 = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert response2.status_code == 401


@pytest.mark.asyncio
async def test_login_brute_force_lockout(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "brute@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "brute-slug",
        },
    )
    for _ in range(5):
        await client.post(
            "/api/v1/auth/login",
            json={"email": "brute@test.com", "password": "wrong"},
        )
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "brute@test.com", "password": "wrong"},
    )
    assert response.status_code == 429
    assert response.json()["code"] == "TOO_MANY_REQUESTS"
    assert "Retry-After" in response.headers


@pytest.mark.asyncio
async def test_login_resets_failed_count(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={
            "email": "reset@test.com",
            "password": "Password123",
            "first_name": "A",
            "last_name": "B",
            "slug": "reset-slug",
        },
    )
    for _ in range(3):
        await client.post(
            "/api/v1/auth/login",
            json={"email": "reset@test.com", "password": "wrong"},
        )
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "reset@test.com", "password": "Password123"},
    )
    assert response.status_code == 200
