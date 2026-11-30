"""Data transfer objects for the Telegram Bot API."""

from __future__ import annotations

from datetime import datetime

from pydantic import ConfigDict, Field

from archipy.models.dtos.base_dtos import BaseDTO
from archipy.models.types.telegram_types import TelegramChatType


class TelegramBaseDTO(BaseDTO):
    """Base Telegram DTO that preserves unknown Bot API fields.

    Telegram adds fields to its objects over time. Known fields are typed, and
    unknown fields stay available through ``model_extra`` instead of being
    discarded.
    """

    model_config = ConfigDict(
        extra="allow",
        frozen=True,
        from_attributes=True,
        populate_by_name=True,
        str_strip_whitespace=False,
        validate_default=True,
        arbitrary_types_allowed=True,
    )


class TelegramUserDTO(TelegramBaseDTO):
    """Telegram user or bot account."""

    id: int = Field(description="Unique user identifier")
    is_bot: bool = Field(description="Whether the account is a bot")
    first_name: str = Field(description="First name")
    last_name: str | None = Field(default=None, description="Last name")
    username: str | None = Field(default=None, description="Username without the leading @")
    language_code: str | None = Field(default=None, description="IETF language tag of the user's language")
    is_premium: bool | None = Field(default=None, description="Whether the user has Telegram Premium")
    added_to_attachment_menu: bool | None = Field(
        default=None,
        description="Whether the bot is added to the attachment menu",
    )
    can_join_groups: bool | None = Field(default=None, description="Whether the bot can join groups")
    can_read_all_group_messages: bool | None = Field(
        default=None,
        description="Whether the bot can read all group messages",
    )
    supports_inline_queries: bool | None = Field(default=None, description="Whether the bot supports inline queries")
    can_connect_to_business: bool | None = Field(
        default=None,
        description="Whether the bot can connect to a business account",
    )
    has_main_web_app: bool | None = Field(default=None, description="Whether the bot has a main Web App")


class TelegramChatDTO(TelegramBaseDTO):
    """Telegram chat."""

    id: int = Field(description="Unique chat identifier")
    type: TelegramChatType = Field(description="Chat type")
    title: str | None = Field(default=None, description="Title of a group, supergroup or channel")
    username: str | None = Field(default=None, description="Username of a private chat, supergroup or channel")
    first_name: str | None = Field(default=None, description="First name of the other party in a private chat")
    last_name: str | None = Field(default=None, description="Last name of the other party in a private chat")
    is_forum: bool | None = Field(default=None, description="Whether the supergroup is a forum")


class TelegramMessageEntityDTO(TelegramBaseDTO):
    """Special entity inside a message text or caption."""

    type: str = Field(description="Entity type, for example bold or text_link")
    offset: int = Field(description="UTF-16 code unit offset of the entity")
    length: int = Field(description="UTF-16 code unit length of the entity")
    url: str | None = Field(default=None, description="URL opened when the entity is tapped")
    user: TelegramUserDTO | None = Field(default=None, description="User mentioned by the entity")
    language: str | None = Field(default=None, description="Programming language of a pre entity")
    custom_emoji_id: str | None = Field(default=None, description="Custom emoji identifier")


class TelegramLinkPreviewOptionsDTO(TelegramBaseDTO):
    """Link preview settings of a message."""

    is_disabled: bool | None = Field(default=None, description="Whether link previews are disabled")
    url: str | None = Field(default=None, description="URL used for the link preview")
    prefer_small_media: bool | None = Field(default=None, description="Prefer a small preview")
    prefer_large_media: bool | None = Field(default=None, description="Prefer a large preview")
    show_above_text: bool | None = Field(default=None, description="Show the preview above the message text")


class TelegramPhotoSizeDTO(TelegramBaseDTO):
    """One size of a photo or thumbnail."""

    file_id: str = Field(description="Identifier for downloading or reusing the file")
    file_unique_id: str = Field(description="Identifier that stays the same for the same file over time")
    width: int = Field(description="Photo width")
    height: int = Field(description="Photo height")
    file_size: int | None = Field(default=None, description="File size in bytes")


class TelegramAnimationDTO(TelegramBaseDTO):
    """Animation file."""

    file_id: str = Field(description="Identifier for downloading or reusing the file")
    file_unique_id: str = Field(description="Identifier that stays the same for the same file over time")
    width: int = Field(description="Animation width")
    height: int = Field(description="Animation height")
    duration: int = Field(description="Animation duration in seconds")
    thumbnail: TelegramPhotoSizeDTO | None = Field(default=None, description="Animation thumbnail")
    file_name: str | None = Field(default=None, description="Original file name")
    mime_type: str | None = Field(default=None, description="MIME type")
    file_size: int | None = Field(default=None, description="File size in bytes")


class TelegramAudioDTO(TelegramBaseDTO):
    """Audio file."""

    file_id: str = Field(description="Identifier for downloading or reusing the file")
    file_unique_id: str = Field(description="Identifier that stays the same for the same file over time")
    duration: int = Field(description="Audio duration in seconds")
    performer: str | None = Field(default=None, description="Performer")
    title: str | None = Field(default=None, description="Track title")
    file_name: str | None = Field(default=None, description="Original file name")
    mime_type: str | None = Field(default=None, description="MIME type")
    file_size: int | None = Field(default=None, description="File size in bytes")
    thumbnail: TelegramPhotoSizeDTO | None = Field(default=None, description="Audio thumbnail")


class TelegramDocumentDTO(TelegramBaseDTO):
    """General file."""

    file_id: str = Field(description="Identifier for downloading or reusing the file")
    file_unique_id: str = Field(description="Identifier that stays the same for the same file over time")
    thumbnail: TelegramPhotoSizeDTO | None = Field(default=None, description="Document thumbnail")
    file_name: str | None = Field(default=None, description="Original file name")
    mime_type: str | None = Field(default=None, description="MIME type")
    file_size: int | None = Field(default=None, description="File size in bytes")


class TelegramVideoDTO(TelegramBaseDTO):
    """Video file."""

    file_id: str = Field(description="Identifier for downloading or reusing the file")
    file_unique_id: str = Field(description="Identifier that stays the same for the same file over time")
    width: int = Field(description="Video width")
    height: int = Field(description="Video height")
    duration: int = Field(description="Video duration in seconds")
    thumbnail: TelegramPhotoSizeDTO | None = Field(default=None, description="Video thumbnail")
    file_name: str | None = Field(default=None, description="Original file name")
    mime_type: str | None = Field(default=None, description="MIME type")
    file_size: int | None = Field(default=None, description="File size in bytes")


class TelegramVideoNoteDTO(TelegramBaseDTO):
    """Video note (round video message)."""

    file_id: str = Field(description="Identifier for downloading or reusing the file")
    file_unique_id: str = Field(description="Identifier that stays the same for the same file over time")
    length: int = Field(description="Video note diameter")
    duration: int = Field(description="Video note duration in seconds")
    thumbnail: TelegramPhotoSizeDTO | None = Field(default=None, description="Video note thumbnail")
    file_size: int | None = Field(default=None, description="File size in bytes")


class TelegramVoiceDTO(TelegramBaseDTO):
    """Voice message."""

    file_id: str = Field(description="Identifier for downloading or reusing the file")
    file_unique_id: str = Field(description="Identifier that stays the same for the same file over time")
    duration: int = Field(description="Voice message duration in seconds")
    mime_type: str | None = Field(default=None, description="MIME type")
    file_size: int | None = Field(default=None, description="File size in bytes")


class TelegramFileDTO(TelegramBaseDTO):
    """File available for download."""

    file_id: str = Field(description="Identifier for downloading or reusing the file")
    file_unique_id: str = Field(description="Identifier that stays the same for the same file over time")
    file_size: int | None = Field(default=None, description="File size in bytes")
    file_path: str | None = Field(
        default=None,
        description="Relative path used to download the file from the Bot API file endpoint",
    )


class TelegramStickerDTO(TelegramBaseDTO):
    """Sticker, custom emoji or mask."""

    file_id: str = Field(description="Identifier for downloading or reusing the file")
    file_unique_id: str = Field(description="Identifier that stays the same for the same file over time")
    type: str = Field(description="Sticker type: regular, mask or custom_emoji")
    width: int = Field(description="Sticker width")
    height: int = Field(description="Sticker height")
    is_animated: bool = Field(description="Whether the sticker is animated")
    is_video: bool = Field(description="Whether the sticker is a video")
    thumbnail: TelegramPhotoSizeDTO | None = Field(default=None, description="Sticker thumbnail")
    emoji: str | None = Field(default=None, description="Emoji associated with the sticker")
    set_name: str | None = Field(default=None, description="Name of the sticker set")
    premium_animation: TelegramFileDTO | None = Field(default=None, description="Premium animation of the sticker")
    custom_emoji_id: str | None = Field(default=None, description="Custom emoji identifier")
    needs_repainting: bool | None = Field(default=None, description="Whether the sticker needs repainting")
    file_size: int | None = Field(default=None, description="File size in bytes")


class TelegramLocationDTO(TelegramBaseDTO):
    """Geographic location."""

    longitude: float = Field(description="Longitude")
    latitude: float = Field(description="Latitude")
    horizontal_accuracy: float | None = Field(default=None, description="Horizontal accuracy in meters")
    live_period: int | None = Field(default=None, description="Live location period in seconds")
    heading: int | None = Field(default=None, description="Direction the user is moving in, in degrees")
    proximity_alert_radius: int | None = Field(default=None, description="Proximity alert radius in meters")


class TelegramContactDTO(TelegramBaseDTO):
    """Phone contact."""

    phone_number: str = Field(description="Phone number")
    first_name: str = Field(description="First name")
    last_name: str | None = Field(default=None, description="Last name")
    user_id: int | None = Field(default=None, description="Telegram user identifier of the contact")
    vcard: str | None = Field(default=None, description="Additional contact data in vCard format")


class TelegramVenueDTO(TelegramBaseDTO):
    """Venue with a location and address."""

    location: TelegramLocationDTO = Field(description="Venue location")
    title: str = Field(description="Venue name")
    address: str = Field(description="Venue address")
    foursquare_id: str | None = Field(default=None, description="Foursquare identifier")
    foursquare_type: str | None = Field(default=None, description="Foursquare type")
    google_place_id: str | None = Field(default=None, description="Google Places identifier")
    google_place_type: str | None = Field(default=None, description="Google Places type")


class TelegramForwardOriginDTO(TelegramBaseDTO):
    """Origin of a forwarded message."""

    type: str = Field(description="Origin type: user, hidden_user, chat or channel")
    date: datetime = Field(description="Date the message was forwarded")
    sender_user: TelegramUserDTO | None = Field(default=None, description="User who sent the original message")
    sender_user_name: str | None = Field(default=None, description="Name of a hidden user")
    sender_chat: TelegramChatDTO | None = Field(default=None, description="Chat that sent the original message")
    chat: TelegramChatDTO | None = Field(default=None, description="Channel that sent the original message")
    message_id: int | None = Field(default=None, description="Original message identifier")
    author_signature: str | None = Field(default=None, description="Author signature of the original message")


class TelegramMessageDTO(TelegramBaseDTO):
    """Telegram message."""

    message_id: int = Field(description="Unique message identifier inside the chat")
    message_thread_id: int | None = Field(default=None, description="Message thread identifier in a forum")
    from_user: TelegramUserDTO | None = Field(default=None, alias="from", description="Sender of the message")
    sender_chat: TelegramChatDTO | None = Field(
        default=None,
        description="Chat that sent the message on behalf of a channel",
    )
    sender_boost_count: int | None = Field(default=None, description="Number of boosts added by the sender")
    sender_business_bot: TelegramUserDTO | None = Field(
        default=None,
        description="Business bot that sent the message",
    )
    date: datetime = Field(description="Date the message was sent")
    business_connection_id: str | None = Field(default=None, description="Business connection identifier")
    chat: TelegramChatDTO = Field(description="Chat the message belongs to")
    forward_origin: TelegramForwardOriginDTO | None = Field(default=None, description="Forward origin")
    is_topic_message: bool | None = Field(default=None, description="Whether the message is a forum topic message")
    is_automatic_forward: bool | None = Field(default=None, description="Whether the message is an automatic forward")
    reply_to_message: TelegramMessageDTO | None = Field(default=None, description="Message this message replies to")
    edit_date: datetime | None = Field(default=None, description="Date the message was last edited")
    has_protected_content: bool | None = Field(default=None, description="Whether content is protected")
    media_group_id: str | None = Field(default=None, description="Media group identifier")
    author_signature: str | None = Field(default=None, description="Author signature")
    text: str | None = Field(default=None, description="Message text")
    entities: list[TelegramMessageEntityDTO] | None = Field(default=None, description="Special entities in the text")
    link_preview_options: TelegramLinkPreviewOptionsDTO | None = Field(default=None, description="Link preview options")
    animation: TelegramAnimationDTO | None = Field(default=None, description="Animation attached to the message")
    audio: TelegramAudioDTO | None = Field(default=None, description="Audio attached to the message")
    document: TelegramDocumentDTO | None = Field(default=None, description="Document attached to the message")
    photo: list[TelegramPhotoSizeDTO] | None = Field(default=None, description="Available photo sizes")
    sticker: TelegramStickerDTO | None = Field(default=None, description="Sticker attached to the message")
    video: TelegramVideoDTO | None = Field(default=None, description="Video attached to the message")
    video_note: TelegramVideoNoteDTO | None = Field(default=None, description="Video note attached to the message")
    voice: TelegramVoiceDTO | None = Field(default=None, description="Voice message attached to the message")
    caption: str | None = Field(default=None, description="Caption of the attached media")
    caption_entities: list[TelegramMessageEntityDTO] | None = Field(
        default=None,
        description="Special entities in the caption",
    )
    show_caption_above_media: bool | None = Field(default=None, description="Whether the caption is above the media")
    has_media_spoiler: bool | None = Field(default=None, description="Whether the media is covered by a spoiler")
    contact: TelegramContactDTO | None = Field(default=None, description="Contact shared in the message")
    location: TelegramLocationDTO | None = Field(default=None, description="Location shared in the message")
    venue: TelegramVenueDTO | None = Field(default=None, description="Venue shared in the message")
    new_chat_members: list[TelegramUserDTO] | None = Field(default=None, description="Members added to the chat")
    left_chat_member: TelegramUserDTO | None = Field(default=None, description="Member removed from the chat")
    new_chat_photo: list[TelegramPhotoSizeDTO] | None = Field(default=None, description="New chat photo")
    pinned_message: TelegramMessageDTO | None = Field(default=None, description="Pinned message")
    migrate_to_chat_id: int | None = Field(default=None, description="Chat the group was migrated to")
    migrate_from_chat_id: int | None = Field(default=None, description="Chat the group was migrated from")


class TelegramCallbackQueryDTO(TelegramBaseDTO):
    """Callback query sent from an inline keyboard button."""

    id: str = Field(description="Unique callback query identifier")
    from_user: TelegramUserDTO = Field(alias="from", description="User who sent the callback query")
    message: TelegramMessageDTO | None = Field(default=None, description="Message the button belongs to")
    inline_message_id: str | None = Field(default=None, description="Inline message identifier")
    chat_instance: str = Field(description="Global identifier of the chat instance")
    data: str | None = Field(default=None, description="Data attached to the callback button")
    game_short_name: str | None = Field(default=None, description="Short name of the game")


class TelegramInlineQueryDTO(TelegramBaseDTO):
    """Inline query sent by a user."""

    id: str = Field(description="Unique inline query identifier")
    from_user: TelegramUserDTO = Field(alias="from", description="User who sent the query")
    query: str = Field(description="Query text")
    offset: str = Field(description="Pagination offset")
    chat_type: str | None = Field(default=None, description="Type of the chat the query was sent from")
    location: TelegramLocationDTO | None = Field(default=None, description="User location")


class TelegramChosenInlineResultDTO(TelegramBaseDTO):
    """Inline query result chosen by a user."""

    result_id: str = Field(description="Identifier of the chosen result")
    from_user: TelegramUserDTO = Field(alias="from", description="User who chose the result")
    query: str = Field(description="Query text")
    location: TelegramLocationDTO | None = Field(default=None, description="User location")
    inline_message_id: str | None = Field(default=None, description="Inline message identifier")


class TelegramUpdateDTO(TelegramBaseDTO):
    """Incoming Telegram update."""

    update_id: int = Field(description="Unique update identifier")
    message: TelegramMessageDTO | None = Field(default=None, description="New message")
    edited_message: TelegramMessageDTO | None = Field(default=None, description="Edited message")
    channel_post: TelegramMessageDTO | None = Field(default=None, description="New channel post")
    edited_channel_post: TelegramMessageDTO | None = Field(default=None, description="Edited channel post")
    business_message: TelegramMessageDTO | None = Field(default=None, description="New business message")
    edited_business_message: TelegramMessageDTO | None = Field(default=None, description="Edited business message")
    callback_query: TelegramCallbackQueryDTO | None = Field(default=None, description="Callback query")
    inline_query: TelegramInlineQueryDTO | None = Field(default=None, description="Inline query")
    chosen_inline_result: TelegramChosenInlineResultDTO | None = Field(default=None, description="Chosen inline result")


class TelegramWebhookInfoDTO(TelegramBaseDTO):
    """Current webhook status of a bot."""

    url: str = Field(description="Webhook URL; empty when no webhook is set")
    has_custom_certificate: bool = Field(description="Whether a custom certificate is used")
    pending_update_count: int = Field(description="Number of updates waiting to be delivered")
    ip_address: str | None = Field(default=None, description="IP address the webhook resolves to")
    last_error_date: datetime | None = Field(default=None, description="Date of the last webhook delivery error")
    last_error_message: str | None = Field(default=None, description="Last webhook delivery error")
    last_synchronization_error_date: datetime | None = Field(
        default=None,
        description="Date of the last synchronization error",
    )
    max_connections: int | None = Field(default=None, description="Maximum allowed webhook connections")
    allowed_updates: list[str] | None = Field(default=None, description="Update types delivered to the webhook")
