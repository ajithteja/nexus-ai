from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# nexus-ai/.env  (backend/app/config.py -> parents[2])
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """All configuration comes from here; nothing else reads os.environ.

    Secrets are SecretStr so repr()/logs show '**********', never the key.
    """

    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    app_name: str = "Nexus AI"
    database_url: str = "postgresql://nexus:nexus_dev@localhost:5432/nexus"

    groq_api_key: SecretStr | None = None
    gemini_api_key: SecretStr | None = None
    openrouter_api_key: SecretStr | None = None
    tavily_api_key: SecretStr | None = None
    langfuse_secret_key: SecretStr | None = None
    langfuse_public_key: SecretStr | None = None
    langfuse_base_url: str = "https://cloud.langfuse.com"


@lru_cache
def get_settings() -> Settings:
    return Settings()
