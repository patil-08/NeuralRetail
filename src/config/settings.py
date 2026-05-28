"""Application settings shared across the platform."""

from functools import lru_cache
from pydantic_settings import BaseSettings
from pydantic_settings import SettingsConfigDict


class Settings(BaseSettings):
    """Central settings object."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    app_name: str = "NeuralRetail"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    streamlit_port: int = 8501

    # ✅ PostgreSQL (HARDCODED TO AVOID ERRORS)
    postgres_db: str = "neural_retail"
    postgres_user: str = "postgres"
    postgres_password: str = "123456"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    database_url: str = "sqlite:///./neural_retail.db"
    jwt_secret_key: str = "change-this-secret-for-production"
    jwt_expire_minutes: int = 60

    @property
    def resolved_database_url(self) -> str:
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
