"""Rubika bot configuration."""

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, SecretStr, field_validator

_BASE_URL_HTTPS_ERROR = "Rubika Bot API base URL must use HTTPS"


class RubikaConfig(BaseModel):
    """Configuration for the Rubika Bot API adapter."""

    model_config = ConfigDict(extra="forbid")

    TOKEN: SecretStr | None = Field(default=None, description="Bot token issued by @BotFather")
    BASE_URL: HttpUrl = Field(
        default=HttpUrl("https://botapi.rubika.ir/v3"),
        description="Bot API base URL; the token and method are appended to it",
    )
    TIMEOUT: float = Field(default=30, gt=0, description="Seconds to wait for a Rubika API response")
    PROXIES: dict[str, str] | None = Field(default=None, description="Optional HTTP/HTTPS/SOCKS proxy settings")

    @field_validator("BASE_URL")
    @classmethod
    def _validate_base_url(cls, url: HttpUrl) -> HttpUrl:
        if url.scheme != "https":
            raise ValueError(_BASE_URL_HTTPS_ERROR)
        return url
