from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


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
    embedding_model: str | None = None
