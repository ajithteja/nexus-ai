from collections.abc import AsyncIterator
from functools import lru_cache

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings


def async_url(url: str) -> str:
    """.env has a plain postgresql:// URL; SQLAlchemy needs the +asyncpg driver in it."""
    return url.replace("postgresql://", "postgresql+asyncpg://", 1)


@lru_cache
def get_engine() -> AsyncEngine:
    # One engine per process = one connection pool, shared by all requests.
    return create_async_engine(
        async_url(get_settings().database_url),
        pool_size=5,
        max_overflow=5,
        pool_pre_ping=True,  # test a pooled connection before use (survives DB restarts)
    )


@lru_cache
def get_sessionmaker() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: one session per request, always closed afterwards."""
    async with get_sessionmaker()() as session:
        yield session


async def get_db_info(session: AsyncSession) -> dict[str, str]:
    """Plain function that takes the session as an argument (no repository class)."""
    version = (await session.execute(text("select current_setting('server_version')"))).scalar_one()
    vector = (
        await session.execute(text("select extversion from pg_extension where extname = 'vector'"))
    ).scalar_one_or_none()
    return {"postgres": version, "pgvector": vector or "not installed"}


async def dispose_engine() -> None:
    """Called at shutdown to close pooled connections cleanly."""
    await get_engine().dispose()
