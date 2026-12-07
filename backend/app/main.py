from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import health
from app.api.errors import register_error_handlers
from app.config import get_settings
from app.db import dispose_engine
from app.logging_config import configure_logging
from app.middleware import request_id_middleware


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield  # startup would go before this line
    await dispose_engine()  # shutdown: close pooled DB connections


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(title=get_settings().app_name, lifespan=lifespan)
    app.add_middleware(request_id_middleware)
    register_error_handlers(app)
    app.include_router(health.router)
    return app


app = create_app()
