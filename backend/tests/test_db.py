import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import get_settings
from app.db import async_url, get_db_info, get_session
from app.main import create_app


def test_async_url_adds_driver():
    assert async_url("postgresql://u:p@h:5432/d") == "postgresql+asyncpg://u:p@h:5432/d"


class _Result:
    def __init__(self, value):
        self.value = value

    def scalar_one(self):
        return self.value

    def scalar_one_or_none(self):
        return self.value


class FakeSession:  # test double: stands in for AsyncSession
    def __init__(self):
        self.answers = iter(["16.15", "0.6.0"])

    async def execute(self, _query):
        return _Result(next(self.answers))


class BrokenSession:
    async def execute(self, _query):
        raise ConnectionError("password authentication failed for user nexus")


def client_with(session) -> TestClient:
    app = create_app()

    async def override():
        yield session

    app.dependency_overrides[get_session] = override
    return TestClient(app, raise_server_exceptions=False)


def test_health_db_with_fake_session():
    res = client_with(FakeSession()).get("/health/db")
    assert res.status_code == 200
    assert res.json() == {"status": "ok", "postgres": "16.15", "pgvector": "0.6.0"}


def test_health_db_unreachable_returns_503_without_leaking_details():
    res = client_with(BrokenSession()).get("/health/db")
    assert res.status_code == 503
    assert res.json()["error"]["code"] == "db_unavailable"
    assert "password" not in res.text


@pytest.mark.live
async def test_real_database_has_pgvector():
    engine = create_async_engine(async_url(get_settings().database_url))
    try:
        async with engine.connect() as conn:
            from sqlalchemy.ext.asyncio import AsyncSession

            async with AsyncSession(bind=conn) as session:
                info = await get_db_info(session)
    finally:
        await engine.dispose()
    assert info["pgvector"] != "not installed"
