from typing import Literal

from pydantic import SecretBytes
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        case_sensitive=True,
    )

    # API
    PROJECT_NAME: str

    HOST: str
    PORT: int
    DEBUG: bool

    # SMTP
    SMTP_HOST: str
    SMTP_PASSWORD: str
    SMTP_USER: str
    SMTP_PORT: int
    SMTP_USE_TLS: bool

    # Authentication
    USER_CODE_SECRET: SecretBytes | None = None
    AUTH_JWT_SECRET: SecretBytes | None = None
    AUTH_ORIGIN: str | None = None
    AUTH_JWT_ISSUER: str = "pconfig"
    AUTH_JWT_AUDIENCE: str = "pconfig-api"

    # Database
    DATABASE_URL: str
    TEST_DATABASE_URL: str | None = None
    ELASTICSEARCH_URL: str

    # Logger
    LOG_LEVEL: Literal["CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"]


settings = Settings()
