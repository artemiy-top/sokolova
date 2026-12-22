from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.infrastructure.database.engine import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        yield
    finally:
        await engine.dispose()
