from pydantic import ValidationError
import pytest

from app.core.config import Settings


def test_development_settings_allow_local_defaults():
    settings = Settings(_env_file=None)
    assert settings.environment == "development"


def test_production_requires_a_unique_long_jwt_secret():
    with pytest.raises(ValidationError):
        Settings(_env_file=None, environment="production")


def test_production_rejects_wildcard_cors_and_debug():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            environment="production",
            jwt_secret_key="a-unique-secret-that-is-long-enough-123",
            cors_origins=["*"],
        )
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            environment="production",
            jwt_secret_key="a-unique-secret-that-is-long-enough-123",
            debug=True,
        )


def test_production_requires_an_explicit_database_url():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            environment="production",
            database_url="postgresql+asyncpg://audegency:audegency_dev_password@localhost:5432/audegency",
            jwt_secret_key="a-unique-secret-that-is-long-enough-123",
        )
