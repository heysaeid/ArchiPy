"""Payload models for the Rubika Bot API."""

from __future__ import annotations

from typing import Self

from pydantic import ConfigDict, Field, HttpUrl, model_validator

from archipy.models.dtos.base_dtos import BaseDTO
from archipy.models.types.rubika_types import (
    RubikaButtonCalendarType,
    RubikaButtonLocationType,
    RubikaButtonSelectionGet,
    RubikaButtonSelectionSearch,
    RubikaButtonSelectionType,
    RubikaButtonTextboxKeypadType,
    RubikaButtonTextboxLineType,
    RubikaButtonType,
    RubikaMetadataType,
)


class RubikaDTO(BaseDTO):
    """Base DTO for Rubika payloads.

    Rubika transports message text verbatim, so whitespace is preserved instead of
    being stripped by ``BaseDTO``. Unknown response fields are ignored so a new
    server-side field cannot break an existing bot.
    """

    model_config = ConfigDict(str_strip_whitespace=False)


class RubikaFile(RubikaDTO):
    """Reference to a file stored by Rubika."""

    file_id: str | None = None
    file_name: str | None = None
    size: str | None = None


class RubikaBot(RubikaDTO):
    """Bot profile returned by ``getMe``."""

    bot_id: str = Field(..., min_length=1)
    bot_title: str | None = None
    avatar: RubikaFile | None = None
    description: str | None = None
    username: str | None = None
    start_message: str | None = None
    share_url: str | None = None


class RubikaBotCommand(RubikaDTO):
    """A command shown in the bot menu."""

    command: str = Field(..., min_length=1, description="Command name without the leading slash")
    description: str = Field(..., min_length=1)


class RubikaChat(RubikaDTO):
    """Chat metadata returned by ``getChat``.

    Fields depend on the chat type: private chats carry names, groups and channels
    carry a title. ``chat_type`` stays a string so new server-side values do not
    break parsing; compare it against :class:`~archipy.models.types.rubika_types.RubikaChatType`.
    """

    chat_id: str = Field(..., min_length=1)
    chat_type: str | None = None
    user_id: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    title: str | None = None
    username: str | None = None


class RubikaSticker(RubikaDTO):
    """Sticker attached to a message."""

    sticker_id: str | None = None
    file: RubikaFile | None = None
    emoji_character: str | None = None


class RubikaContactMessage(RubikaDTO):
    """Contact card attached to a message."""

    phone_number: str | None = None
    first_name: str | None = None
    last_name: str | None = None


class RubikaPollState(RubikaDTO):
    """Current state of a poll."""

    state: str | None = None
    selection_index: int | None = None
    percent_vote_options: list[int] = Field(default_factory=list)
    total_vote: int | None = None
    show_total_votes: bool | None = None


class RubikaPoll(RubikaDTO):
    """Poll attached to a message."""

    question: str | None = None
    options: list[str] = Field(default_factory=list)
    poll_status: RubikaPollState | None = None


class RubikaLocation(RubikaDTO):
    """Geographic coordinates."""

    longitude: str | None = None
    latitude: str | None = None


class RubikaAuxData(RubikaDTO):
    """Interaction metadata attached to a message or inline-message event."""

    start_id: str | None = None
    button_id: str | None = None


class RubikaForwardedFrom(RubikaDTO):
    """Origin of a forwarded message."""

    type_from: str | None = None
    message_id: str | None = None
    from_chat_id: str | None = None
    from_sender_id: str | None = None


class RubikaMessage(RubikaDTO):
    """A message received from Rubika.

    ``sender_type`` stays a string so new server-side values do not break parsing;
    compare it against :class:`~archipy.models.types.rubika_types.RubikaMessageSenderType`.
    """

    message_id: str | None = None
    text: str | None = None
    time: int | None = None
    is_edited: bool = False
    sender_type: str | None = None
    sender_id: str | None = None
    aux_data: RubikaAuxData | None = None
    file: RubikaFile | None = None
    reply_to_message_id: str | None = None
    forwarded_from: RubikaForwardedFrom | None = None
    forwarded_no_link: str | None = None
    location: RubikaLocation | None = None
    sticker: RubikaSticker | None = None
    contact_message: RubikaContactMessage | None = None
    poll: RubikaPoll | None = None


class RubikaInlineMessage(RubikaDTO):
    """Payload delivered when a user taps an inline keypad button."""

    sender_id: str | None = None
    text: str | None = None
    file: RubikaFile | None = None
    location: RubikaLocation | None = None
    aux_data: RubikaAuxData | None = None
    message_id: str | None = None
    chat_id: str | None = None


class RubikaEvent(RubikaDTO):
    """Membership event attached to an update."""

    type: str | None = None
    access_list: list[str] | None = None
    join_type: str | None = None


class RubikaUpdate(RubikaDTO):
    """A single update returned by ``getUpdates`` or posted to a webhook.

    ``type`` stays a string so new server-side values do not break parsing; compare
    it against :class:`~archipy.models.types.rubika_types.RubikaUpdateType`.
    """

    type: str
    chat_id: str | None = None
    removed_message_id: str | None = None
    new_message: RubikaMessage | None = None
    updated_message: RubikaMessage | None = None
    event_data: RubikaEvent | None = None


class RubikaButtonSelectionItem(RubikaDTO):
    """One choice of a selection button."""

    text: str = Field(..., min_length=1)
    image_url: HttpUrl | None = None
    type: RubikaButtonSelectionType | None = None


class RubikaButtonSelection(RubikaDTO):
    """Configuration of a ``Selection`` button."""

    selection_id: str = Field(..., min_length=1)
    items: list[RubikaButtonSelectionItem] = Field(default_factory=list)
    search_type: RubikaButtonSelectionSearch | None = None
    get_type: RubikaButtonSelectionGet | None = None
    is_multi_selection: bool | None = None
    columns_count: str | None = None
    title: str | None = None


class RubikaButtonCalendar(RubikaDTO):
    """Configuration of a ``Calendar`` button."""

    type: RubikaButtonCalendarType
    default_value: str | None = None
    min_year: str | None = None
    max_year: str | None = None
    title: str | None = None


class RubikaButtonNumberPicker(RubikaDTO):
    """Configuration of a ``NumberPicker`` button."""

    min_value: str | None = None
    max_value: str | None = None
    default_value: str | None = None
    title: str | None = None


class RubikaButtonStringPicker(RubikaDTO):
    """Configuration of a ``StringPicker`` button."""

    items: list[str] = Field(default_factory=list)
    default_value: str | None = None
    title: str | None = None


class RubikaButtonTextbox(RubikaDTO):
    """Configuration of a ``Textbox`` button."""

    type_line: RubikaButtonTextboxLineType = RubikaButtonTextboxLineType.SINGLE_LINE
    type_keypad: RubikaButtonTextboxKeypadType = RubikaButtonTextboxKeypadType.STRING
    place_holder: str | None = None
    title: str | None = None
    default_value: str | None = None


class RubikaButtonLocation(RubikaDTO):
    """Configuration of a ``Location`` button."""

    type: RubikaButtonLocationType
    default_pointer_location: RubikaLocation | None = None
    default_map_location: RubikaLocation | None = None
    title: str | None = None


class RubikaButton(RubikaDTO):
    """A keypad button.

    The payload field matching ``type`` must be provided for buttons that carry
    button-specific configuration.
    """

    id: str = Field(..., min_length=1)
    type: RubikaButtonType
    button_text: str = Field(..., min_length=1)
    button_selection: RubikaButtonSelection | None = None
    button_calendar: RubikaButtonCalendar | None = None
    button_number_picker: RubikaButtonNumberPicker | None = None
    button_string_picker: RubikaButtonStringPicker | None = None
    button_location: RubikaButtonLocation | None = None
    button_textbox: RubikaButtonTextbox | None = None

    @model_validator(mode="after")
    def _require_type_payload(self) -> Self:
        required = {
            RubikaButtonType.SELECTION: ("button_selection", self.button_selection),
            RubikaButtonType.CALENDAR: ("button_calendar", self.button_calendar),
            RubikaButtonType.NUMBER_PICKER: ("button_number_picker", self.button_number_picker),
            RubikaButtonType.STRING_PICKER: ("button_string_picker", self.button_string_picker),
            RubikaButtonType.LOCATION: ("button_location", self.button_location),
            RubikaButtonType.TEXTBOX: ("button_textbox", self.button_textbox),
        }
        payload = required.get(self.type)
        if payload is not None and payload[1] is None:
            message = f"{payload[0]} is required for {self.type.value} buttons"
            raise ValueError(message)
        return self


class RubikaKeypadRow(RubikaDTO):
    """A horizontal row of keypad buttons."""

    buttons: list[RubikaButton] = Field(..., min_length=1)


class RubikaKeypad(RubikaDTO):
    """Inline or chat keypad."""

    rows: list[RubikaKeypadRow] = Field(..., min_length=1)
    resize_keyboard: bool | None = None
    one_time_keyboard: bool | None = None


class RubikaMetadataPart(RubikaDTO):
    """Formatting applied to one span of a message."""

    type: RubikaMetadataType
    from_index: int = Field(..., ge=0, description="Start index in UTF-16 code units")
    length: int = Field(..., gt=0, description="Span length in UTF-16 code units")
    link_url: HttpUrl | None = None
    mention_text_user_id: str | None = None

    @model_validator(mode="after")
    def _require_type_payload(self) -> Self:
        if self.type == RubikaMetadataType.LINK and self.link_url is None:
            message = "link_url is required for Link metadata"
            raise ValueError(message)
        if self.type == RubikaMetadataType.MENTION_TEXT and not self.mention_text_user_id:
            message = "mention_text_user_id is required for MentionText metadata"
            raise ValueError(message)
        return self


class RubikaMetadata(RubikaDTO):
    """Formatting instructions sent with a message."""

    meta_data_parts: list[RubikaMetadataPart] = Field(..., min_length=1, max_length=30)
