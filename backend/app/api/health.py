from typing import Annotated

from fastapi import APIRouter, Depends

from app.config import Settings, get_settings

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
