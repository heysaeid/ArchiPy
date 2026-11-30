"""Request DTOs for the Rubika Bot API."""

from __future__ import annotations

from typing import Self

from pydantic import Field, HttpUrl, field_validator, model_validator

from archipy.models.dtos.rubika.models import (
    RubikaBotCommand,
    RubikaDTO,
    RubikaKeypad,
    RubikaMetadata,
)
from archipy.models.types.rubika_types import (
    RubikaChatKeypadType,
    RubikaEndpointType,
)


class SendMessageRequestDTO(RubikaDTO):
    """Request for ``sendMessage``."""

    chat_id: str = Field(..., min_length=1)
    text: str
    chat_keypad: RubikaKeypad | None = None
    inline_keypad: RubikaKeypad | None = None
    metadata: RubikaMetadata | None = None
    disable_notification: bool = False
    reply_to_message_id: str | None = None
    chat_keypad_type: RubikaChatKeypadType | None = None

    @model_validator(mode="after")
    def _require_keypad_for_new_type(self) -> Self:
        if self.chat_keypad_type == RubikaChatKeypadType.NEW and self.chat_keypad is None:
            message = "chat_keypad is required when chat_keypad_type is New"
            raise ValueError(message)
        return self


class SendPollRequestDTO(RubikaDTO):
    """Request for ``sendPoll``."""

    chat_id: str = Field(..., min_length=1)
    question: str = Field(..., min_length=1)
    options: list[str] = Field(..., min_length=2)


class SendLocationRequestDTO(RubikaDTO):
    """Request for ``sendLocation``."""

    chat_id: str = Field(..., min_length=1)
    latitude: str
    longitude: str
    disable_notification: bool = False
    reply_to_message_id: str | None = None
    chat_keypad: RubikaKeypad | None = None
    inline_keypad: RubikaKeypad | None = None
    chat_keypad_type: RubikaChatKeypadType | None = None


class SendContactRequestDTO(RubikaDTO):
    """Request for ``sendContact``."""

    chat_id: str = Field(..., min_length=1)
    first_name: str = Field(..., min_length=1)
    last_name: str
    phone_number: str = Field(..., min_length=1)
    disable_notification: bool = False
    reply_to_message_id: str | None = None
    chat_keypad: RubikaKeypad | None = None
    inline_keypad: RubikaKeypad | None = None
    chat_keypad_type: RubikaChatKeypadType | None = None


class SendFileRequestDTO(RubikaDTO):
    """Request for ``sendFile``."""

    chat_id: str = Field(..., min_length=1)
    file_id: str = Field(..., min_length=1)
    text: str | None = None
    disable_notification: bool = False
    reply_to_message_id: str | None = None
    chat_keypad: RubikaKeypad | None = None
    inline_keypad: RubikaKeypad | None = None
    chat_keypad_type: RubikaChatKeypadType | None = None


class GetUpdatesRequestDTO(RubikaDTO):
    """Request for ``getUpdates`` (long polling)."""

    offset_id: str | None = None
    limit: int | None = Field(default=None, ge=1)


class ForwardMessageRequestDTO(RubikaDTO):
    """Request for ``forwardMessage``."""

    from_chat_id: str = Field(..., min_length=1)
    message_id: str = Field(..., min_length=1)
    to_chat_id: str = Field(..., min_length=1)
    disable_notification: bool = False


class SetCommandsRequestDTO(RubikaDTO):
    """Request for ``setCommands``."""

    bot_commands: list[RubikaBotCommand] = Field(..., min_length=1)


class UpdateBotEndpointsRequestDTO(RubikaDTO):
    """Request for ``updateBotEndpoints``.

    Rubika only calls HTTPS endpoints, so plain HTTP URLs are rejected before the
    request leaves the adapter.
    """

    url: HttpUrl
    type: RubikaEndpointType

    @field_validator("url")
    @classmethod
    def _require_https(cls, value: HttpUrl) -> HttpUrl:
        if value.scheme != "https":
            message = "Webhook endpoint URL must use https"
            raise ValueError(message)
        return value
