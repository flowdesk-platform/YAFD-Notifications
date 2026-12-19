from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    APP_NAME: str = "FlowDesk Notifications Service"
    APP_PORT: int = 8000
    APP_HOST: str = "0.0.0.0"

    # Rel DB
    DB_URL: str
    DB_USER: str
    DB_PASSWORD: str
    DB_NAME: str
    DB_HOST: str
    DB_PORT: int

    # Broker
    RABBITMQ_URL: str
    RABBITMQ_USER: str
    RABBITMQ_PASSWORD: str
    RABBITMQ_HOST: str
    RABBITMQ_PORT: int
    AUTH_JWKS_URL: str = "http://auth:8000/.well-known/jwks.json"
    AUTH_API_URL: str = "http://auth:8000"
    AUTH_ISSUER: str = "http://localhost:8002"

    # # Auth
    # JWT_SECRET_KEY: str
    # JWT_ALGORITHM: str
    # JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore


settings = get_settings()
