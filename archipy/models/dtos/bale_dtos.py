"""DTOs for the Bale Messenger Bot API adapter."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal, Self

from pydantic import (
    Field,
    HttpUrl,
    SerializerFunctionWrapHandler,
    field_validator,
    model_serializer,
    model_validator,
)

from archipy.models.dtos.base_dtos import BaseDTO

_INLINE_BUTTON_ACTION_ERROR = "an inline keyboard button must define exactly one action"
_WEBHOOK_HTTPS_ERROR = "Bale webhooks must use HTTPS"
_WEBHOOK_PORT_ERROR = "Bale webhooks only support ports 88 and 443"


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


class BaleInputFileDTO(BaseDTO):
    """A file uploaded with ``multipart/form-data``."""

    filename: str = Field(..., min_length=1)
    content: bytes
    mime_type: str | None = None


class BaleUserDTO(BaseDTO):
    """A Bale user or bot."""

    id: int
    is_bot: bool = False
    first_name: str
    last_name: str | None = None
    username: str | None = None
    language_code: str | None = None
    has_main_web_app: bool | None = None
    has_topics_enabled: bool | None = None
    allows_users_to_create_topics: bool | None = None


class BaleChatDTO(BaseDTO):
    """A Bale conversation."""

    id: int
    type: str
    title: str | None = None
    username: str | None = None
    first_name: str | None = None
    last_name: str | None = None


class BaleChatPhotoDTO(BaseDTO):
    """Profile photo of a Bale conversation."""

    small_file_id: str
    small_file_unique_id: str
    big_file_id: str
    big_file_unique_id: str


class BaleChatFullInfoDTO(BaleChatDTO):
    """Detailed information returned by ``getChat``."""

    photo: BaleChatPhotoDTO | None = None
    bio: str | None = None
    description: str | None = None
    invite_link: str | None = None
    linked_chat_id: int | None = None


class BaleMessageEntityDTO(BaseDTO):
    """A formatted region inside a message text."""

    type: str
    offset: int = Field(..., ge=0)
    length: int = Field(..., ge=0)
    url: str | None = None
    user: BaleUserDTO | None = None


class BalePhotoSizeDTO(BaseDTO):
    """One size of a photo or thumbnail."""

    file_id: str
    file_unique_id: str
    width: int
    height: int
    file_size: int | None = None


class BaleAnimationDTO(BaseDTO):
    """An animation (GIF or silent MPEG-4 video)."""

    file_id: str
    file_unique_id: str
    width: int
    height: int
    duration: int
    thumbnail: BalePhotoSizeDTO | None = None
    file_name: str | None = None
    mime_type: str | None = None
    file_size: int | None = None


class BaleAudioDTO(BaseDTO):
    """An audio file."""

    file_id: str
    file_unique_id: str
    duration: int
    title: str | None = None
    file_name: str | None = None
    mime_type: str | None = None
    file_size: int | None = None


class BaleDocumentDTO(BaseDTO):
    """A general file."""

    file_id: str
    file_unique_id: str
    thumbnail: BalePhotoSizeDTO | None = None
    file_name: str | None = None
    mime_type: str | None = None
    file_size: int | None = None


class BaleVideoDTO(BaseDTO):
    """A video file."""

    file_id: str
    file_unique_id: str
    width: int
    height: int
    duration: int
    thumbnail: BalePhotoSizeDTO | None = None
    file_name: str | None = None
    mime_type: str | None = None
    file_size: int | None = None


class BaleVoiceDTO(BaseDTO):
    """A voice message."""

    file_id: str
    file_unique_id: str
    duration: int | None = None
    mime_type: str | None = None
    file_size: int | None = None


class BaleStickerDTO(BaseDTO):
    """A sticker."""

    file_id: str
    file_unique_id: str
    type: str
    width: int
    height: int
    file_size: int | None = None


class BaleContactDTO(BaseDTO):
    """A shared phone contact."""

    phone_number: str
    first_name: str
    last_name: str | None = None
    user_id: int | None = None


class BaleLocationDTO(BaseDTO):
    """A shared map location."""

    longitude: float
    latitude: float


class BaleInvoiceDTO(BaseDTO):
    """An invoice attached to a message."""

    title: str
    description: str
    total_amount: int


class BaleSuccessfulPaymentDTO(BaseDTO):
    """Receipt of a successful wallet payment."""

    currency: str
    total_amount: int
    invoice_payload: str
    telegram_payment_charge_id: str
    provider_payment_charge_id: str


class BaleWebAppDataDTO(BaseDTO):
    """Data sent from a mini-app to the bot."""

    data: str


class BaleForumTopicCreatedDTO(BaseDTO):
    """Service message announcing a new forum topic."""

    name: str


class BaleWebAppInfoDTO(BaseDTO):
    """Mini-app descriptor."""

    url: HttpUrl


class BaleCopyTextButtonDTO(BaseDTO):
    """Inline button that copies text to the clipboard."""

    text: str = Field(..., min_length=1, max_length=256)


class BaleInlineKeyboardButtonDTO(BaseDTO):
    """One button of an inline keyboard.

    Exactly one action field (``url``, ``callback_data``, ``web_app`` or ``copy_text``) must be set.
    """

    text: str
    url: str | None = None
    callback_data: str | None = Field(default=None, min_length=1, max_length=64)
    web_app: BaleWebAppInfoDTO | None = None
    copy_text: BaleCopyTextButtonDTO | None = None
    style: BaleButtonStyle | None = None
    disabled: bool = False

    @model_validator(mode="after")
    def _require_single_action(self) -> Self:
        actions = (self.url, self.callback_data, self.web_app, self.copy_text)
        if sum(action is not None for action in actions) != 1:
            raise ValueError(_INLINE_BUTTON_ACTION_ERROR)
        return self

    @model_serializer(mode="wrap")
    def _serialize_disabled(self, handler: SerializerFunctionWrapHandler) -> dict[str, object]:
        data = handler(self)
        if data.get("disabled") is True:
            data["disabled"] = {}
        else:
            data.pop("disabled", None)
        return data


class BaleInlineKeyboardMarkupDTO(BaseDTO):
    """Inline keyboard attached to a message."""

    inline_keyboard: list[list[BaleInlineKeyboardButtonDTO]]


class BaleKeyboardButtonDTO(BaseDTO):
    """One button of a reply keyboard."""

    text: str
    request_contact: bool | None = None
    request_location: bool | None = None
    web_app: BaleWebAppInfoDTO | None = None
    style: BaleButtonStyle | None = None


class BaleReplyKeyboardMarkupDTO(BaseDTO):
    """Custom reply keyboard."""

    keyboard: list[list[str | BaleKeyboardButtonDTO]]


class BaleReplyKeyboardRemoveDTO(BaseDTO):
    """Instruction to hide the current reply keyboard."""

    remove_keyboard: Literal[True] = True


type BaleReplyMarkupDTO = BaleInlineKeyboardMarkupDTO | BaleReplyKeyboardMarkupDTO | BaleReplyKeyboardRemoveDTO


class BaleMessageDTO(BaseDTO):
    """A message exchanged through the Bale Bot API."""

    message_id: int
    message_thread_id: int | None = None
    from_user: BaleUserDTO | None = Field(default=None, alias="from")
    date: int
    chat: BaleChatDTO
    sender_chat: BaleChatDTO | None = None
    forward_from: BaleUserDTO | None = None
    forward_from_chat: BaleChatDTO | None = None
    forward_from_message_id: int | None = None
    forward_date: int | None = None
    reply_to_message: BaleMessageDTO | None = None
    edit_date: int | None = None
    media_group_id: str | None = None
    text: str | None = None
    entities: list[BaleMessageEntityDTO] | None = None
    animation: BaleAnimationDTO | None = None
    audio: BaleAudioDTO | None = None
    document: BaleDocumentDTO | None = None
    photo: list[BalePhotoSizeDTO] | None = None
    sticker: BaleStickerDTO | None = None
    video: BaleVideoDTO | None = None
    voice: BaleVoiceDTO | None = None
    caption: str | None = None
    caption_entities: list[BaleMessageEntityDTO] | None = None
    contact: BaleContactDTO | None = None
    location: BaleLocationDTO | None = None
    new_chat_members: list[BaleUserDTO] | None = None
    left_chat_member: BaleUserDTO | None = None
    invoice: BaleInvoiceDTO | None = None
    successful_payment: BaleSuccessfulPaymentDTO | None = None
    web_app_data: BaleWebAppDataDTO | None = None
    reply_markup: BaleInlineKeyboardMarkupDTO | None = None
    forum_topic_created: BaleForumTopicCreatedDTO | None = None


class BaleCallbackQueryDTO(BaseDTO):
    """Callback triggered by an inline keyboard button."""

    id: str
    from_user: BaleUserDTO = Field(..., alias="from")
    message: BaleMessageDTO | None = None
    data: str | None = None


class BalePreCheckoutQueryDTO(BaseDTO):
    """Payment awaiting confirmation from the bot."""

    id: str
    from_user: BaleUserDTO = Field(..., alias="from")
    currency: str
    total_amount: int
    invoice_payload: str


class BaleUpdateDTO(BaseDTO):
    """One update delivered by polling or a webhook."""

    update_id: int
    message: BaleMessageDTO | None = None
    edited_message: BaleMessageDTO | None = None
    callback_query: BaleCallbackQueryDTO | None = None
    pre_checkout_query: BalePreCheckoutQueryDTO | None = None


class BaleMessageIdDTO(BaseDTO):
    """Identifier returned by ``copyMessage``."""

    message_id: int


class BaleFileDTO(BaseDTO):
    """Metadata needed to download a file."""

    file_id: str
    file_unique_id: str
    file_size: int | None = None
    file_path: str | None = None


class BaleWebhookInfoDTO(BaseDTO):
    """Current webhook state."""

    url: str = ""


class BaleResponseParametersDTO(BaseDTO):
    """Retry hints attached to a failed Bale API response."""

    retry_after: int | None = None


class BaleBotCommandDTO(BaseDTO):
    """A command shown in the Bale command menu."""

    command: str = Field(..., min_length=2, max_length=32, pattern=r"^[A-Za-z0-9_]+$")
    description: str = Field(..., min_length=1, max_length=256)


class BaleSendMessageRequestDTO(BaseDTO):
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


class BaleSendMediaRequestDTO(BaseDTO):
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


class BaleEditMessageTextRequestDTO(BaseDTO):
    """Request for ``editMessageText``."""

    chat_id: int | str
    message_id: int
    text: str = Field(..., min_length=1, max_length=4096)
    reply_markup: BaleInlineKeyboardMarkupDTO | None = None


class BaleAnswerCallbackQueryRequestDTO(BaseDTO):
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


BaleMessageDTO.model_rebuild()
BaleCallbackQueryDTO.model_rebuild()
BaleUpdateDTO.model_rebuild()
