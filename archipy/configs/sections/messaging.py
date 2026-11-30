"""Messaging bot configuration."""

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, SecretStr


class RubikaBotConfig(BaseModel):
    """Configuration for the Rubika Bot API adapter."""

    model_config = ConfigDict(extra="forbid")

    TOKEN: SecretStr | None = Field(default=None, description="Bot token issued by @BotFather")
    BASE_URL: HttpUrl = Field(
        default=HttpUrl("https://botapi.rubika.ir/v3"),
        description="Bot API base URL; the token and method are appended to it",
    )
    TIMEOUT: float = Field(default=30, gt=0, description="Seconds to wait for a Rubika API response")
    PROXIES: dict[str, str] | None = Field(default=None, description="Optional proxy settings")
