from collections.abc import AsyncGenerator
from functools import lru_cache
from typing import Annotated

from fastapi import Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.core.security import TenantContext, get_tenant_context


@lru_cache(maxsize=1)
def get_engine() -> AsyncEngine:
    return create_async_engine(settings.database_url, pool_pre_ping=True)


@lru_cache(maxsize=1)
def get_session_factory() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), expire_on_commit=False)


async def set_postgres_tenant_rls(session: AsyncSession, tenant_id: str) -> None:
    """Bind the PostgreSQL session to the authenticated tenant for Row-Level Security."""
    dialect = session.bind.dialect.name if session.bind is not None else ""
    if dialect == "postgresql":
        await session.execute(
            text("SELECT set_config('app.current_tenant_id', :tid, true)"),
            {"tid": tenant_id},
        )


async def get_tenant_session(
    ctx: Annotated[TenantContext, Depends(get_tenant_context)],
) -> AsyncGenerator[AsyncSession, None]:
    """Provide an async DB session scoped to the authenticated tenant via RLS."""
    async with get_session_factory()() as session:
        async with session.begin():
            await set_postgres_tenant_rls(session, str(ctx.tenant_id))
            yield session
