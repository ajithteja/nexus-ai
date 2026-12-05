from fastapi import FastAPI

from app.api import health
from app.api.errors import register_error_handlers
from app.config import get_settings
from app.logging_config import configure_logging
from app.middleware import request_id_middleware


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(title=get_settings().app_name)
    app.add_middleware(request_id_middleware)
    register_error_handlers(app)
    app.include_router(health.router)
    return app


app = create_app()
