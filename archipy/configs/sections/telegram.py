"""Telegram Bot API configuration."""

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class TelegramConfig(BaseModel):
    """Configuration settings for the Telegram Bot API adapter.

    Controls the bot token, Bot API endpoint, request timeouts, transport
    settings, and upload/download limits.
    """

    model_config = ConfigDict(extra="forbid")

    BOT_TOKEN: SecretStr | None = Field(
        default=None,
        description="Bot token issued by @BotFather; keep it out of source control",
    )
    BASE_URL: str = Field(
        default="https://api.telegram.org",
        description="Bot API base URL; point it at a local Bot API server for self-hosted deployments",
    )
    TIMEOUT: float = Field(default=30.0, gt=0, description="Timeout in seconds for Bot API requests")
    LONG_POLL_TIMEOUT: int = Field(
        default=30,
        ge=0,
        le=50,
        description="Default getUpdates long-poll timeout in seconds; 0 disables long polling",
    )
    DOWNLOAD_TIMEOUT: float = Field(default=60.0, gt=0, description="Timeout in seconds for file downloads")
    MAX_DOWNLOAD_SIZE: int = Field(
        default=20 * 1024 * 1024,
        gt=0,
        description="Maximum file download size in bytes",
    )
    MAX_UPLOAD_SIZE: int = Field(
        default=50 * 1024 * 1024,
        gt=0,
        description="Maximum local file upload size in bytes",
    )
    VERIFY_SSL: bool = Field(default=True, description="Verify the Bot API server's TLS certificate")
    CA_BUNDLE: str | None = Field(
        default=None,
        description=(
            "Path to a CA bundle used to verify the Bot API server certificate (ignored when VERIFY_SSL is False)"
        ),
    )
    PROXY: str | None = Field(
        default=None,
        description="Proxy URL for Bot API requests, for example http://proxy:3128",
    )
    MAX_CONNECTIONS: int = Field(default=10, gt=0, description="Maximum number of concurrent HTTP connections")
    MAX_KEEPALIVE_CONNECTIONS: int = Field(
        default=5,
        ge=0,
        description="Maximum number of idle HTTP connections kept alive",
    )
