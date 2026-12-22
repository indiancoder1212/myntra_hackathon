from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "AUDEGENCY API"
    environment: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    database_url: str = (
        "postgresql+asyncpg://audegency:audegency_dev_password@localhost:5432/audegency"
    )
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    sql_echo: bool = False
    jwt_secret_key: str = "development-only-change-this-secret-before-deployment"
    access_token_expire_minutes: int = 20
    refresh_token_expire_days: int = 30
    ai_provider_api_key: str = ""
    ai_provider_base_url: str = "https://api.openai.com/v1"
    ai_provider_model: str = "gpt-4o-mini"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
