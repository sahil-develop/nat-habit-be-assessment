import os

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://taskflow:taskflow@localhost:5432/taskflow_test")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/2")
os.environ.setdefault("CELERY_BROKER_URL", "redis://localhost:6379/2")
os.environ.setdefault("CELERY_RESULT_BACKEND", "redis://localhost:6379/3")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret")

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.core.cache as cache
from app.core.cache import get_redis
from app.core.config import settings
from app.db.database import Base, get_db
from app.main import app


@pytest.fixture(autouse=True)
async def reset_redis_client():
    # module-level redis client is tied to an event loop, and each test gets a new one
    cache._redis = None
    yield
    if cache._redis is not None:
        await cache._redis.aclose()
        cache._redis = None


@pytest.fixture
async def db_session():
    engine = create_async_engine(settings.database_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(engine, expire_on_commit=False)
    async with session_maker() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
async def client(db_session):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    await get_redis().flushdb()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


async def signup_and_login(client: AsyncClient, email: str, password: str = "password123") -> str:
    await client.post("/auth/signup", json={"email": email, "password": password})
    response = await client.post("/auth/login", json={"email": email, "password": password})
    return response.json()["access_token"]
