import asyncio

from asyncpg import PostgresError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import create_async_engine

from app.core.config import settings

engine = create_async_engine(settings.async_url, pool_pre_ping=True)


async def check_database() -> bool:
    try:
        async with asyncio.timeout(4), engine.connect() as connection:
            return await connection.scalar(text("SELECT 1")) == 1
    except (OSError, SQLAlchemyError, PostgresError):
        return False
