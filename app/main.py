from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.errors import register_handlers
from app.api.health import router as health_router
from app.api.routers import auth, calendar, subscriptions
from app.lifespan import lifespan

WEB = Path(__file__).parent / "web"


def create_app() -> FastAPI:
    app = FastAPI(title="Менеджер подписок", lifespan=lifespan)
    app.include_router(health_router, prefix="/api")
    register_handlers(app)
    for router in (auth.router, subscriptions.router, calendar.router):
        app.include_router(router, prefix="/api/v1")
    # статика подключается последней, чтобы не перекрывать /api и /docs
    app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
    return app


app = create_app()
