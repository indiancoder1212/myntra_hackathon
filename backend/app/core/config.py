from functools import lru_cache

from pydantic import model_validator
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

    @model_validator(mode="after")
    def validate_production_security(self):
        if self.environment.casefold() == "production":
            if (
                self.jwt_secret_key == "development-only-change-this-secret-before-deployment"
                or len(self.jwt_secret_key) < 32
            ):
                raise ValueError("Production requires a unique JWT_SECRET_KEY of at least 32 characters")
            if "*" in self.cors_origins:
                raise ValueError("Production CORS_ORIGINS cannot contain wildcard origins")
            if self.debug:
                raise ValueError("DEBUG must be false in production")
            if self.database_url == (
                "postgresql+asyncpg://audegency:audegency_dev_password@localhost:5432/audegency"
            ):
                raise ValueError("Production requires an explicit DATABASE_URL")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
