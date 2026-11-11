import json
import logging
import secrets
from functools import lru_cache
from typing import Annotated, Literal

from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

logger = logging.getLogger(__name__)

_WEAK_SECRET_KEYS = {
    "",
    "your-secret-key",
    "change-this-to-a-long-random-secret-key-in-production",
    "change_this_to_a_long_random_secret",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Defaults to a local SQLite file so the app runs with zero setup.
    # Point this at MySQL/MariaDB for a production-like setup, e.g.
    #   mysql+pymysql://root:password@127.0.0.1:3306/ComplaintManagement
    DATABASE_URL: str = "sqlite:///./ccms.db"

    JWT_SECRET_KEY: str = Field(
        default="",
        validation_alias=AliasChoices("JWT_SECRET_KEY", "SECRET_KEY"),
    )
    JWT_ALGORITHM: str = Field(
        default="HS256",
        validation_alias=AliasChoices("JWT_ALGORITHM", "ALGORITHM"),
    )
    JWT_EXPIRY_MINUTES: int = Field(
        default=60,
        validation_alias=AliasChoices(
            "JWT_EXPIRY_MINUTES",
            "ACCESS_TOKEN_EXPIRE_MINUTES",
        ),
    )

    # NoDecode: let the validator below parse the raw env string instead of
    # pydantic-settings insisting on JSON for list fields.
    ALLOWED_ORIGINS: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173"]
    )

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def parse_allowed_origins(cls, v):
        """Accept 'https://a.com,https://b.com' or a JSON list from .env / the shell."""
        if isinstance(v, str):
            stripped = v.strip()
            if stripped.startswith("["):
                return json.loads(stripped)
            return [item.strip() for item in stripped.split(",") if item.strip()]
        if isinstance(v, (list, tuple)):
            return list(v)
        return v

    RATE_LIMIT_DEFAULT: str = "100/minute"
    RATE_LIMIT_AUTH: str = "10/minute"
    RATE_LIMIT_COMPLAINT_CREATE: str = "20/minute"

    # Optional. Leave empty to run without Redis (in-memory rate limiting and
    # token blacklist). Example: redis://localhost:6379/0
    REDIS_URL: str = ""
    REDIS_TTL_SECONDS: int = 300
    REDIS_JWT_BLACKLIST_TTL: int = 3600

    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_NAME: str = "Complaint Management System"
    SMTP_FROM_EMAIL: str = ""
    NOTIFICATIONS_ENABLED: bool = True
    EMAIL_ENABLED: bool = True  # separate control for email attempts (in addition to NOTIFICATIONS_ENABLED)

    ML_MODEL_PATH: str = "app/ml/models/classifier.joblib"
    ML_MIN_TRAINING_SAMPLES: int = 50
    ML_CONFIDENCE_THRESHOLD: float = 0.6

    # Local Qwen department routing (Ollama-compatible API).
    # If Ollama is not running, routing falls back to keyword matching.
    LOCAL_QWEN_ROUTING_ENABLED: bool = True
    LOCAL_LLM_BASE_URL: str = "http://127.0.0.1:11434"
    LOCAL_LLM_MODEL: str = "qwen3.5:4b"
    LOCAL_LLM_TIMEOUT_SECONDS: float = 12.0
    AI_ROUTING_MIN_CONFIDENCE: float = 0.45
    AUTO_ASSIGN_DEPARTMENT_STAFF: bool = True

    UPLOAD_DIR: str = "./uploads"

    APP_ENV: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = False

    # Create missing tables automatically on startup (safe: never drops/alters).
    AUTO_CREATE_TABLES: bool = True
    # Run the hourly priority recalculation + weekly ML retrain jobs.
    # Disable on all but one instance when running multiple API workers.
    SCHEDULER_ENABLED: bool = True

    @model_validator(mode="after")
    def validate_secret_key(self) -> "Settings":
        weak = self.JWT_SECRET_KEY in _WEAK_SECRET_KEYS or len(self.JWT_SECRET_KEY) < 32
        if not weak:
            return self
        if self.APP_ENV != "development":
            raise ValueError(
                "Set a strong SECRET_KEY in .env (minimum 32 characters). "
                "Generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
            )
        # Development convenience: generate a throwaway key so the app starts
        # out of the box. Tokens become invalid whenever the server restarts.
        self.JWT_SECRET_KEY = secrets.token_hex(32)
        logger.warning(
            "SECRET_KEY is missing or weak; using a temporary random key for development. "
            "Set SECRET_KEY in .env to keep users logged in across restarts."
        )
        return self

    @property
    def is_sqlite(self) -> bool:
        return self.DATABASE_URL.startswith("sqlite")


@lru_cache()
def get_settings() -> Settings:
    return Settings()
