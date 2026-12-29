from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

RESPONSE_RESERVE = 1024


class Settings(BaseSettings):
    model_config = SettingsConfigDict(secrets_dir="/run/secrets")

    app_env: str = "development"
    log_level: str = "INFO"
    database_url: str
    qdrant_url: str

    ai_provider: str | None = None
    ai_base_url: str | None = None
    ai_api_key: SecretStr | None = None
    llm_model: str | None = None
    llm_context_window: int = Field(default=32768, gt=RESPONSE_RESERVE)
    embedding_model: str | None = None
