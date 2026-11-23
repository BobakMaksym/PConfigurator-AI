from typing import Literal

from pydantic import PositiveInt, SecretBytes
from pydantic_settings import BaseSettings, SettingsConfigDict

PASSWORD_HASH_ITERATIONS = 600_000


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
    AUTH_ACCESS_TTL_SECONDS: PositiveInt = 5 * 60
    AUTH_SESSION_TTL_SECONDS: PositiveInt = 24 * 60 * 60
    AUTH_SESSION_CLEANUP_INTERVAL_SECONDS: PositiveInt = 24 * 60 * 60
    AUTH_ACCESS_COOKIE: str = "access_token"
    AUTH_REFRESH_COOKIE: str = "refresh_token"
    USER_CODE_TTL_MINUTES: PositiveInt = 5
    USER_CODE_MAX_ATTEMPTS: PositiveInt = 5

    # Database
    DATABASE_URL: str
    TEST_DATABASE_URL: str | None = None
    ELASTICSEARCH_URL: str

    # Logger
    LOG_LEVEL: Literal["CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"]

    # API Keys
    OPENAI_API_KEY: str


settings = Settings()
