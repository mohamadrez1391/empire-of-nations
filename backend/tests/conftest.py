"""Test fixtures for Empire of Nations."""
import os
os.environ["RATE_LIMIT_ENABLED"] = "false"
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.core.database import Base, get_db
from app.main import app

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def override_get_db():
    async with TestSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
async def test_user(client):
    resp = await client.post("/api/v1/auth/register/", json={
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpass123",
        "confirm_password": "testpass123",
        "display_name": "Test User",
    })
    assert resp.status_code == 201
    login_resp = await client.post("/api/v1/auth/login/", json={
        "username": "testuser",
        "password": "testpass123",
    })
    token = login_resp.json()["access"]
    return {"user": resp.json(), "token": token}


@pytest.fixture
async def admin_user(client):
    resp = await client.post("/api/v1/auth/register/", json={
        "username": "admin",
        "email": "admin@example.com",
        "password": "adminpass123",
        "confirm_password": "adminpass123",
        "display_name": "Admin",
    })
    # Make superuser directly in DB
    async with TestSessionLocal() as session:
        from app.models.user import User
        from sqlalchemy import select
        result = await session.execute(select(User).where(User.username == "admin"))
        user = result.scalar_one()
        user.is_superuser = True
        await session.commit()
    login_resp = await client.post("/api/v1/auth/login/", json={
        "username": "admin",
        "password": "adminpass123",
    })
    token = login_resp.json()["access"]
    return {"user": resp.json(), "token": token}


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}
