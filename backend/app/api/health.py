from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.errors import AppError
from app.config import Settings, get_settings
from app.db import get_db_info, get_session

router = APIRouter(tags=["health"])


@router.get("/health")
def health(settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, object]:
    # Report which providers are configured (booleans only, never values).
    return {
        "status": "ok",
        "app": settings.app_name,
        "providers_configured": {
            "groq": settings.groq_api_key is not None,
            "gemini": settings.gemini_api_key is not None,
            "openrouter": settings.openrouter_api_key is not None,
            "tavily": settings.tavily_api_key is not None,
            "langfuse": settings.langfuse_secret_key is not None,
        },
    }


@router.get("/health/db")
async def health_db(session: Annotated[AsyncSession, Depends(get_session)]) -> dict[str, str]:
    try:
        info = await get_db_info(session)
    except Exception as exc:  # DB down/unreachable: say so clearly, without leaking the DSN
        raise AppError("db_unavailable", "Database is not reachable", 503) from exc
    return {"status": "ok", **info}
