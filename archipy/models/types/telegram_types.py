"""Telegram Bot API type definitions."""

from collections.abc import Mapping, Sequence
from enum import StrEnum

type TelegramChatId = int | str

type TelegramJsonValue = str | int | float | bool | Mapping[str, TelegramJsonValue] | Sequence[TelegramJsonValue] | None


class TelegramChatType(StrEnum):
    """Type of a Telegram chat.

    Attributes:
        PRIVATE: One-to-one chat between a user and the bot.
        GROUP: Small group chat.
        SUPERGROUP: Large group chat with additional features.
        CHANNEL: Broadcast channel.
    """

    PRIVATE = "private"
    GROUP = "group"
    SUPERGROUP = "supergroup"
    CHANNEL = "channel"


class TelegramParseMode(StrEnum):
    """Formatting mode applied to Telegram message text.

    Attributes:
        HTML: HTML-style formatting.
        MARKDOWN: Legacy Markdown formatting.
        MARKDOWN_V2: MarkdownV2 formatting.
    """

    HTML = "HTML"
    MARKDOWN = "Markdown"
    MARKDOWN_V2 = "MarkdownV2"


class TelegramChatAction(StrEnum):
    """Action shown in a Telegram chat while preparing a message.

    Attributes:
        TYPING: Typing a text message.
        UPLOAD_PHOTO: Uploading a photo.
        RECORD_VIDEO: Recording a video.
        UPLOAD_VIDEO: Uploading a video.
        RECORD_VOICE: Recording a voice message.
        UPLOAD_VOICE: Uploading a voice message.
        UPLOAD_DOCUMENT: Uploading a document.
        FIND_LOCATION: Finding a location.
        RECORD_VIDEO_NOTE: Recording a video note.
        UPLOAD_VIDEO_NOTE: Uploading a video note.
        CHOOSE_STICKER: Choosing a sticker.
    """

    TYPING = "typing"
    UPLOAD_PHOTO = "upload_photo"
    RECORD_VIDEO = "record_video"
    UPLOAD_VIDEO = "upload_video"
    RECORD_VOICE = "record_voice"
    UPLOAD_VOICE = "upload_voice"
    UPLOAD_DOCUMENT = "upload_document"
    FIND_LOCATION = "find_location"
    RECORD_VIDEO_NOTE = "record_video_note"
    UPLOAD_VIDEO_NOTE = "upload_video_note"
    CHOOSE_STICKER = "choose_sticker"
