"""Bale Messenger bot configuration."""

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, SecretStr, field_validator

_BASE_URL_HTTPS_ERROR = "Bale Bot API base URL must use HTTPS"


class BaleConfig(BaseModel):
    """Configuration for the Bale Messenger Bot API adapter.

    Attributes:
        TOKEN: Bot token issued by Bale BotFather.
        BASE_URL: Bale Bot API origin. The token is appended by the adapter.
        BUSINESS_MODE: Use the business API path (``/business/bot<token>``).
        TIMEOUT: Seconds to wait for a Bale API response; keep it above the ``getUpdates`` timeout.
        PROXIES: Optional proxy settings; the first configured scheme is used.
    """

    model_config = ConfigDict(extra="forbid")

    TOKEN: SecretStr | None = Field(default=None, description="Bot token issued by Bale BotFather")
    BASE_URL: HttpUrl = Field(default=HttpUrl("https://tapi.bale.ai"), description="Bale Bot API origin")
    BUSINESS_MODE: bool = Field(
        default=False,
        description="Send requests through the business API path (/business/bot<token>)",
    )
    TIMEOUT: float = Field(
        default=30,
        gt=0,
        description="Seconds to wait for a Bale Bot API response; keep it above the getUpdates timeout",
    )
    PROXIES: dict[str, str] | None = Field(default=None, description="Optional HTTP/HTTPS/SOCKS proxy settings")

    @field_validator("BASE_URL")
    @classmethod
    def _validate_base_url(cls, url: HttpUrl) -> HttpUrl:
        if url.scheme != "https":
            raise ValueError(_BASE_URL_HTTPS_ERROR)
        return url
