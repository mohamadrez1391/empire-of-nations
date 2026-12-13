"""Tests for authentication endpoints."""
import pytest
from tests.conftest import auth_header


@pytest.mark.asyncio
async def test_register(client):
    resp = await client.post("/api/v1/auth/register/", json={
        "username": "newuser",
        "email": "new@example.com",
        "password": "newpass123",
        "confirm_password": "newpass123",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["username"] == "newuser"
    assert data["email"] == "new@example.com"
    assert "id" in data


@pytest.mark.asyncio
async def test_register_duplicate(client):
    await client.post("/api/v1/auth/register/", json={
        "username": "dupuser",
        "email": "dup@example.com",
        "password": "duppass123",
        "confirm_password": "duppass123",
    })
    resp = await client.post("/api/v1/auth/register/", json={
        "username": "dupuser",
        "email": "dup2@example.com",
        "password": "duppass123",
        "confirm_password": "duppass123",
    })
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_register_password_mismatch(client):
    resp = await client.post("/api/v1/auth/register/", json={
        "username": "mismatch",
        "email": "mismatch@example.com",
        "password": "pass12345",
        "confirm_password": "different123",
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_login(client, test_user):
    resp = await client.post("/api/v1/auth/login/", json={
        "username": "testuser",
        "password": "testpass123",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "access" in data
    assert "refresh" in data


@pytest.mark.asyncio
async def test_login_invalid_credentials(client):
    resp = await client.post("/api/v1/auth/login/", json={
        "username": "nonexistent",
        "password": "wrongpass",
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_me(client, test_user):
    resp = await client.get("/api/v1/auth/me/", headers=auth_header(test_user["token"]))
    assert resp.status_code == 200
    assert resp.json()["username"] == "testuser"


@pytest.mark.asyncio
async def test_update_me(client, test_user):
    resp = await client.put("/api/v1/auth/me/", headers=auth_header(test_user["token"]),
        json={"display_name": "Updated Name"})
    assert resp.status_code == 200
    assert resp.json()["display_name"] == "Updated Name"


@pytest.mark.asyncio
async def test_change_password(client, test_user):
    resp = await client.post("/api/v1/auth/me/password/", headers=auth_header(test_user["token"]),
        json={"current_password": "testpass123", "new_password": "newpass456"})
    assert resp.status_code == 200
    # Verify old password no longer works
    resp = await client.post("/api/v1/auth/login/", json={
        "username": "testuser", "password": "testpass123"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token(client, test_user):
    login = await client.post("/api/v1/auth/login/", json={
        "username": "testuser", "password": "testpass123"})
    refresh = login.json()["refresh"]
    resp = await client.post("/api/v1/auth/refresh/", json={"refresh": refresh})
    assert resp.status_code == 200
    assert "access" in resp.json()


@pytest.mark.asyncio
async def test_refresh_invalid_token(client):
    resp = await client.post("/api/v1/auth/refresh/", json={"refresh": "garbage.token.here"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_refresh_with_access_token_rejected(client, test_user):
    # Wrong token type must be rejected, not accepted as a refresh token.
    resp = await client.post("/api/v1/auth/refresh/", json={"refresh": test_user["token"]})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_refresh_expired_token(client, test_user):
    from datetime import timedelta
    from app.core.security import create_refresh_token
    expired = create_refresh_token(
        {"sub": "1"}, expires_delta=timedelta(minutes=-5))
    resp = await client.post("/api/v1/auth/refresh/", json={"refresh": expired})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_refresh_rotation(client, test_user):
    from tests.conftest import auth_header
    login = await client.post("/api/v1/auth/login/", json={
        "username": "testuser", "password": "testpass123"})
    old_access, old_refresh = login.json()["access"], login.json()["refresh"]
    resp = await client.post("/api/v1/auth/refresh/", json={"refresh": old_refresh})
    assert resp.status_code == 200
    new_access, new_refresh = resp.json()["access"], resp.json()["refresh"]
    # Rotation: backend issues a fresh pair (fresh expirations, not an echo).
    from jose import jwt as _jwt
    old_claims = _jwt.get_unverified_claims(old_refresh)
    new_claims = _jwt.get_unverified_claims(new_refresh)
    assert new_claims["type"] == "refresh"
    assert new_claims["exp"] >= old_claims["exp"]
    # New access token works.
    me = await client.get("/api/v1/auth/me/", headers=auth_header(new_access))
    assert me.status_code == 200
    # Rotated refresh token chains into a further refresh.
    resp2 = await client.post("/api/v1/auth/refresh/", json={"refresh": new_refresh})
    assert resp2.status_code == 200
    assert "access" in resp2.json()


@pytest.mark.asyncio
async def test_get_user_stats(client, test_user):
    resp = await client.get("/api/v1/auth/me/stats/", headers=auth_header(test_user["token"]))
    assert resp.status_code == 200
    data = resp.json()
    assert "total_countries" in data
    assert "total_worlds" in data
