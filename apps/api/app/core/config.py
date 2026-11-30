from functools import lru_cache
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

OIDC_ALLOWED_ALGORITHMS = frozenset(
    {
        "EdDSA",
        "ES256",
        "ES384",
        "ES512",
        "PS256",
        "PS384",
        "PS512",
        "RS256",
        "RS384",
        "RS512",
    }
)
LOCAL_OIDC_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
EMBEDDING_DIMENSIONS = 1536


class Settings(BaseSettings):
    app_name: str = "NexusAI API"
    app_env: str = "development"
    database_url: str = (
        "postgresql+psycopg://nexusai:nexusai_dev@localhost:5433/nexusai"
    )
    api_v1_prefix: str = "/api/v1"
    oidc_issuer: str | None = Field(default=None, min_length=1)
    oidc_audience: str | None = Field(default=None, min_length=1)
    oidc_jwks_uri: str | None = Field(default=None, min_length=1)
    oidc_allowed_algorithms: list[str] = Field(default_factory=lambda: ["RS256"])
    oidc_jwks_timeout_seconds: float = Field(default=5, gt=0, le=30)
    oidc_jwks_cache_ttl_seconds: int = Field(default=300, gt=0, le=3600)
    oidc_jwks_refresh_cooldown_seconds: int = Field(default=5, ge=0, le=60)
    oidc_clock_skew_seconds: int = Field(default=30, ge=0, le=120)
    dev_auth_enabled: bool = False
    dev_auth_secret: SecretStr | None = None

    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    openai_api_key: SecretStr | None = None
    openai_model: str = "gpt-4.1-mini"

    embedding_provider: str = "openai"
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = Field(default=EMBEDDING_DIMENSIONS, gt=0)
    embedding_batch_size: int = Field(default=64, ge=1, le=2048)
    embedding_timeout_seconds: float = Field(default=30, gt=0, le=120)

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
    storage_backend: str = "local"
    storage_local_dir: str = "storage_data"

    @field_validator("oidc_issuer", "oidc_jwks_uri")
    @classmethod
    def validate_oidc_https_url(cls, value: str | None) -> str | None:
        if value is None:
            return None

        parsed = urlsplit(value)
        if (
            not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
        ):
            raise ValueError("OIDC URLs must include a host and no user credentials")
        if parsed.query or parsed.fragment:
            raise ValueError("OIDC URLs must not include query strings or fragments")
        if parsed.scheme != "https" and not (
            parsed.scheme == "http" and parsed.hostname in LOCAL_OIDC_HOSTS
        ):
            raise ValueError("OIDC URLs must use HTTPS except for loopback hosts")
        return value

    @field_validator("oidc_allowed_algorithms")
    @classmethod
    def validate_oidc_algorithms(cls, value: list[str]) -> list[str]:
        if not value or len(value) != len(set(value)):
            raise ValueError("OIDC algorithms must be a non-empty unique list")
        unsupported = set(value) - OIDC_ALLOWED_ALGORITHMS
        if unsupported:
            raise ValueError("OIDC algorithms contain unsupported values")
        return value

    @field_validator("embedding_dimensions")
    @classmethod
    def validate_embedding_dimensions(cls, value: int) -> int:
        if value != EMBEDDING_DIMENSIONS:
            raise ValueError(
                "EMBEDDING_DIMENSIONS must match the database vector schema "
                f"({EMBEDDING_DIMENSIONS}); changing it requires a schema "
                "migration and re-embedding existing documents"
            )
        return value

    @model_validator(mode="after")
    def validate_oidc_configuration(self) -> "Settings":
        oidc_values = (self.oidc_issuer, self.oidc_audience, self.oidc_jwks_uri)
        if any(oidc_values) and not all(oidc_values):
            raise ValueError(
                "OIDC issuer, audience, and JWKS URI must be configured together"
            )
        if self.dev_auth_enabled:
            if self.app_env.lower() != "development":
                raise ValueError(
                    "Development authentication cannot be enabled outside development"
                )
            if self.dev_auth_secret is None:
                raise ValueError(
                    "DEV_AUTH_SECRET is required when dev authentication is enabled"
                )
            if len(self.dev_auth_secret.get_secret_value()) < 32:
                raise ValueError("DEV_AUTH_SECRET must contain at least 32 characters")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
