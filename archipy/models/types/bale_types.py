"""Bale Messenger Bot API type definitions."""

from enum import StrEnum


class BaleChatAction(StrEnum):
    """Chat actions accepted by the Bale ``sendChatAction`` method."""

    TYPING = "typing"
    UPLOAD_PHOTO = "upload_photo"
    RECORD_VIDEO = "record_video"
    UPLOAD_VIDEO = "upload_video"
    RECORD_VOICE = "record_voice"
    UPLOAD_VOICE = "upload_voice"
    CHOOSE_STICKER = "choose_sticker"


class BaleButtonStyle(StrEnum):
    """Bale-specific button colors."""

    PRIMARY = "primary"
    SUCCESS = "success"
    DANGER = "danger"
