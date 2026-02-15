"""Application settings loaded from environment variables."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Gmail MCP server configuration.

    Values are loaded from environment variables prefixed with GMAIL_MCP_.
    A .env file in the project root is also supported.
    """

    model_config = SettingsConfigDict(
        env_prefix="GMAIL_MCP_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # Server
    host: str = "0.0.0.0"
    port: int = 9107
    log_level: str = "INFO"

    # Security
    token_key: str = ""  # Fernet key — REQUIRED
    token_path: str = "data/gmail_token.json.enc"

    # Google OAuth
    google_client_json: str = "data/google_client_secret.json"

    # CORS
    cors_origins: str = ""

    # Production mode
    production: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        if not self.cors_origins:
            return []
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
