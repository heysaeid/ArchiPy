"""Port interfaces for the Bale Messenger Bot API."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Sequence

    from archipy.models.dtos.bale import (
        BaleAnswerCallbackQueryRequestDTO,
        BaleBotCommandDTO,
        BaleChatFullInfoDTO,
        BaleEditMessageTextRequestDTO,
        BaleFileDTO,
        BaleForwardMessageRequestDTO,
        BaleGetUpdatesRequestDTO,
        BaleMessageDTO,
        BaleMessageIdDTO,
        BaleSendMediaRequestDTO,
        BaleSendMessageRequestDTO,
        BaleSetWebhookRequestDTO,
        BaleUpdateDTO,
        BaleUserDTO,
        BaleWebhookInfoDTO,
    )
    from archipy.models.types.bale_types import BaleChatAction


class BaleBotPort(ABC):
    """Contract for the synchronous Bale Bot API adapter."""

    @abstractmethod
    def get_me(self) -> BaleUserDTO:
        """Return the bot identity.

        Raises:
            InvalidTokenError: If the token is invalid.
            NetworkError: If the Bale API is unreachable.
        """
        raise NotImplementedError

    @abstractmethod
    def get_updates(self, request: BaleGetUpdatesRequestDTO | None = None) -> list[BaleUpdateDTO]:
        """Fetch updates using long polling."""
        raise NotImplementedError

    @abstractmethod
    def set_webhook(self, request: BaleSetWebhookRequestDTO) -> bool:
        """Register an HTTPS webhook URL."""
        raise NotImplementedError

    @abstractmethod
    def delete_webhook(self) -> bool:
        """Remove the webhook and return to polling."""
        raise NotImplementedError

    @abstractmethod
    def get_webhook_info(self) -> BaleWebhookInfoDTO:
        """Return the current webhook state."""
        raise NotImplementedError

    @abstractmethod
    def get_chat(self, chat_id: int | str) -> BaleChatFullInfoDTO:
        """Return full information about a chat."""
        raise NotImplementedError

    @abstractmethod
    def send_message(self, request: BaleSendMessageRequestDTO) -> BaleMessageDTO:
        """Send a text message."""
        raise NotImplementedError

    @abstractmethod
    def forward_message(self, request: BaleForwardMessageRequestDTO) -> BaleMessageDTO:
        """Forward a message without changing its content."""
        raise NotImplementedError

    @abstractmethod
    def copy_message(self, request: BaleForwardMessageRequestDTO) -> BaleMessageIdDTO:
        """Copy a message without a link to the original."""
        raise NotImplementedError

    @abstractmethod
    def send_photo(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send a photo by ``file_id``, URL, or upload."""
        raise NotImplementedError

    @abstractmethod
    def send_audio(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send an audio file by ``file_id``, URL, or upload."""
        raise NotImplementedError

    @abstractmethod
    def send_document(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send a document by ``file_id``, URL, or upload."""
        raise NotImplementedError

    @abstractmethod
    def send_video(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send a video by ``file_id``, URL, or upload."""
        raise NotImplementedError

    @abstractmethod
    def send_animation(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send an animation by ``file_id``, URL, or upload."""
        raise NotImplementedError

    @abstractmethod
    def send_voice(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send a voice message by ``file_id``, URL, or upload."""
        raise NotImplementedError

    @abstractmethod
    def send_chat_action(self, chat_id: int | str, action: BaleChatAction) -> bool:
        """Show a typing or upload status in a chat."""
        raise NotImplementedError

    @abstractmethod
    def get_file(self, file_id: str) -> BaleFileDTO:
        """Return metadata and a temporary download path for a file."""
        raise NotImplementedError

    @abstractmethod
    def download_file(self, file_id: str) -> bytes:
        """Download a file by ``file_id``."""
        raise NotImplementedError

    @abstractmethod
    def edit_message_text(self, request: BaleEditMessageTextRequestDTO) -> BaleMessageDTO | bool:
        """Edit the text of a message."""
        raise NotImplementedError

    @abstractmethod
    def delete_message(self, chat_id: int | str, message_id: int) -> bool:
        """Delete a message."""
        raise NotImplementedError

    @abstractmethod
    def answer_callback_query(self, request: BaleAnswerCallbackQueryRequestDTO) -> bool:
        """Answer an inline keyboard callback."""
        raise NotImplementedError

    @abstractmethod
    def set_my_commands(self, commands: Sequence[BaleBotCommandDTO]) -> bool:
        """Replace the bot command menu."""
        raise NotImplementedError

    @abstractmethod
    def get_my_commands(self) -> list[BaleBotCommandDTO]:
        """Return the bot command menu."""
        raise NotImplementedError

    @abstractmethod
    def delete_my_commands(self) -> bool:
        """Clear the bot command menu."""
        raise NotImplementedError

    @abstractmethod
    def close(self) -> None:
        """Close the underlying HTTP client."""
        raise NotImplementedError


class AsyncBaleBotPort(ABC):
    """Contract for the asynchronous Bale Bot API adapter."""

    @abstractmethod
    async def get_me(self) -> BaleUserDTO:
        """Return the bot identity."""
        raise NotImplementedError

    @abstractmethod
    async def get_updates(self, request: BaleGetUpdatesRequestDTO | None = None) -> list[BaleUpdateDTO]:
        """Fetch updates using long polling."""
        raise NotImplementedError

    @abstractmethod
    async def set_webhook(self, request: BaleSetWebhookRequestDTO) -> bool:
        """Register an HTTPS webhook URL."""
        raise NotImplementedError

    @abstractmethod
    async def delete_webhook(self) -> bool:
        """Remove the webhook and return to polling."""
        raise NotImplementedError

    @abstractmethod
    async def get_webhook_info(self) -> BaleWebhookInfoDTO:
        """Return the current webhook state."""
        raise NotImplementedError

    @abstractmethod
    async def get_chat(self, chat_id: int | str) -> BaleChatFullInfoDTO:
        """Return full information about a chat."""
        raise NotImplementedError

    @abstractmethod
    async def send_message(self, request: BaleSendMessageRequestDTO) -> BaleMessageDTO:
        """Send a text message."""
        raise NotImplementedError

    @abstractmethod
    async def forward_message(self, request: BaleForwardMessageRequestDTO) -> BaleMessageDTO:
        """Forward a message without changing its content."""
        raise NotImplementedError

    @abstractmethod
    async def copy_message(self, request: BaleForwardMessageRequestDTO) -> BaleMessageIdDTO:
        """Copy a message without a link to the original."""
        raise NotImplementedError

    @abstractmethod
    async def send_photo(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send a photo by ``file_id``, URL, or upload."""
        raise NotImplementedError

    @abstractmethod
    async def send_audio(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send an audio file by ``file_id``, URL, or upload."""
        raise NotImplementedError

    @abstractmethod
    async def send_document(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send a document by ``file_id``, URL, or upload."""
        raise NotImplementedError

    @abstractmethod
    async def send_video(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send a video by ``file_id``, URL, or upload."""
        raise NotImplementedError

    @abstractmethod
    async def send_animation(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send an animation by ``file_id``, URL, or upload."""
        raise NotImplementedError

    @abstractmethod
    async def send_voice(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send a voice message by ``file_id``, URL, or upload."""
        raise NotImplementedError

    @abstractmethod
    async def send_chat_action(self, chat_id: int | str, action: BaleChatAction) -> bool:
        """Show a typing or upload status in a chat."""
        raise NotImplementedError

    @abstractmethod
    async def get_file(self, file_id: str) -> BaleFileDTO:
        """Return metadata and a temporary download path for a file."""
        raise NotImplementedError

    @abstractmethod
    async def download_file(self, file_id: str) -> bytes:
        """Download a file by ``file_id``."""
        raise NotImplementedError

    @abstractmethod
    async def edit_message_text(self, request: BaleEditMessageTextRequestDTO) -> BaleMessageDTO | bool:
        """Edit the text of a message."""
        raise NotImplementedError

    @abstractmethod
    async def delete_message(self, chat_id: int | str, message_id: int) -> bool:
        """Delete a message."""
        raise NotImplementedError

    @abstractmethod
    async def answer_callback_query(self, request: BaleAnswerCallbackQueryRequestDTO) -> bool:
        """Answer an inline keyboard callback."""
        raise NotImplementedError

    @abstractmethod
    async def set_my_commands(self, commands: Sequence[BaleBotCommandDTO]) -> bool:
        """Replace the bot command menu."""
        raise NotImplementedError

    @abstractmethod
    async def get_my_commands(self) -> list[BaleBotCommandDTO]:
        """Return the bot command menu."""
        raise NotImplementedError

    @abstractmethod
    async def delete_my_commands(self) -> bool:
        """Clear the bot command menu."""
        raise NotImplementedError

    @abstractmethod
    async def aclose(self) -> None:
        """Close the underlying HTTP client."""
        raise NotImplementedError
