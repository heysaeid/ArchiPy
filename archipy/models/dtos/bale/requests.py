"""Request DTOs for the Bale Messenger Bot API."""

from __future__ import annotations

from pydantic import Field, HttpUrl, field_validator

from archipy.models.dtos.bale.models import BaleDTO, BaleInlineKeyboardMarkupDTO, BaleReplyMarkupDTO
from archipy.models.dtos.base_dtos import BaseDTO

_WEBHOOK_HTTPS_ERROR = "Bale webhooks must use HTTPS"
_WEBHOOK_PORT_ERROR = "Bale webhooks only support ports 88 and 443"


class BaleInputFileDTO(BaseDTO):
    """A file uploaded with ``multipart/form-data``."""

    filename: str = Field(..., min_length=1)
    content: bytes
    mime_type: str | None = None


class BaleSendMessageRequestDTO(BaleDTO):
    """Request for ``sendMessage``."""

    chat_id: int | str
    text: str = Field(..., min_length=1, max_length=4096)
    reply_to_message_id: int | None = None
    message_thread_id: int | None = None
    reply_markup: BaleReplyMarkupDTO | None = None


class BaleForwardMessageRequestDTO(BaseDTO):
    """Request for ``forwardMessage`` and ``copyMessage``."""

    chat_id: int | str
    from_chat_id: int | str
    message_id: int


class BaleSendMediaRequestDTO(BaleDTO):
    """Request for the ``sendPhoto``/``sendAudio``/``sendDocument``/``sendVideo`` family.

    ``media`` may be a Bale ``file_id``, an HTTPS URL, or an uploaded ``BaleInputFileDTO``.
    """

    chat_id: int | str
    media: str | BaleInputFileDTO
    caption: str | None = Field(default=None, max_length=4096)
    reply_to_message_id: int | None = None
    message_thread_id: int | None = None
    reply_markup: BaleReplyMarkupDTO | None = None
    duration: int | None = Field(default=None, ge=0)
    title: str | None = None
    width: int | None = Field(default=None, ge=0)
    height: int | None = Field(default=None, ge=0)


class BaleEditMessageTextRequestDTO(BaleDTO):
    """Request for ``editMessageText``."""

    chat_id: int | str
    message_id: int
    text: str = Field(..., min_length=1, max_length=4096)
    reply_markup: BaleInlineKeyboardMarkupDTO | None = None


class BaleAnswerCallbackQueryRequestDTO(BaleDTO):
    """Request for ``answerCallbackQuery``."""

    callback_query_id: str
    text: str | None = Field(default=None, max_length=200)
    show_alert: bool = False


class BaleGetUpdatesRequestDTO(BaseDTO):
    """Request for ``getUpdates`` long polling."""

    offset: int | None = None
    limit: int = Field(default=100, ge=1, le=100)
    timeout: int = Field(default=0, ge=0)


class BaleSetWebhookRequestDTO(BaseDTO):
    """Request for ``setWebhook``."""

    url: HttpUrl

    @field_validator("url")
    @classmethod
    def _validate_webhook_url(cls, url: HttpUrl) -> HttpUrl:
        if url.scheme != "https":
            raise ValueError(_WEBHOOK_HTTPS_ERROR)
        if url.port not in (None, 88, 443):
            raise ValueError(_WEBHOOK_PORT_ERROR)
        return url
