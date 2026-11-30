"""Port interfaces for the Rubika Bot API."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from archipy.models.dtos.rubika import (
        EndpointUpdateResponseDTO,
        FileDownloadResponseDTO,
        FileIdResponseDTO,
        ForwardMessageRequestDTO,
        ForwardMessageResponseDTO,
        GetUpdatesRequestDTO,
        GetUpdatesResponseDTO,
        MessageIdResponseDTO,
        RubikaBot,
        RubikaChat,
        RubikaKeypad,
        SendContactRequestDTO,
        SendFileRequestDTO,
        SendLocationRequestDTO,
        SendMessageRequestDTO,
        SendPollRequestDTO,
        SetCommandsRequestDTO,
        UpdateBotEndpointsRequestDTO,
        UploadUrlResponseDTO,
    )
    from archipy.models.types.rubika_types import RubikaChatKeypadType, RubikaFileType


class RubikaBotPort(ABC):
    """Contract for a synchronous Rubika messaging bot client.

    The port mirrors the public Rubika Bot API. It owns HTTP transport, request
    validation, and error mapping, but not bot business logic such as dispatch
    loops or command routing.
    """

    @abstractmethod
    def get_me(self) -> RubikaBot:
        """Return the profile of the authenticated bot."""
        raise NotImplementedError

    @abstractmethod
    def send_message(self, request: SendMessageRequestDTO) -> MessageIdResponseDTO:
        """Send a text message, optionally with a keypad and formatting."""
        raise NotImplementedError

    @abstractmethod
    def send_poll(self, request: SendPollRequestDTO) -> MessageIdResponseDTO:
        """Send a poll to a chat."""
        raise NotImplementedError

    @abstractmethod
    def send_location(self, request: SendLocationRequestDTO) -> MessageIdResponseDTO:
        """Send a geographic location to a chat."""
        raise NotImplementedError

    @abstractmethod
    def send_contact(self, request: SendContactRequestDTO) -> MessageIdResponseDTO:
        """Send a contact card to a chat."""
        raise NotImplementedError

    @abstractmethod
    def get_chat(self, chat_id: str) -> RubikaChat:
        """Return metadata for one chat."""
        raise NotImplementedError

    @abstractmethod
    def get_updates(self, request: GetUpdatesRequestDTO) -> GetUpdatesResponseDTO:
        """Fetch a batch of updates (long polling)."""
        raise NotImplementedError

    @abstractmethod
    def forward_message(self, request: ForwardMessageRequestDTO) -> ForwardMessageResponseDTO:
        """Forward a message to another chat."""
        raise NotImplementedError

    @abstractmethod
    def edit_message_text(self, chat_id: str, message_id: str, text: str) -> None:
        """Replace the text of a message sent by the bot."""
        raise NotImplementedError

    @abstractmethod
    def edit_message_keypad(self, chat_id: str, message_id: str, inline_keypad: RubikaKeypad) -> None:
        """Replace the inline keypad of a message sent by the bot."""
        raise NotImplementedError

    @abstractmethod
    def delete_message(self, chat_id: str, message_id: str) -> None:
        """Delete a message."""
        raise NotImplementedError

    @abstractmethod
    def set_commands(self, request: SetCommandsRequestDTO) -> None:
        """Publish the bot command menu."""
        raise NotImplementedError

    @abstractmethod
    def update_bot_endpoints(self, request: UpdateBotEndpointsRequestDTO) -> EndpointUpdateResponseDTO:
        """Register a webhook URL for one endpoint type."""
        raise NotImplementedError

    @abstractmethod
    def edit_chat_keypad(
        self,
        chat_id: str,
        chat_keypad_type: RubikaChatKeypadType,
        chat_keypad: RubikaKeypad | None = None,
    ) -> None:
        """Set or remove the keypad shown below the chat input."""
        raise NotImplementedError

    @abstractmethod
    def get_file(self, file_id: str) -> FileDownloadResponseDTO:
        """Return a temporary download URL for a file."""
        raise NotImplementedError

    @abstractmethod
    def send_file(self, request: SendFileRequestDTO) -> MessageIdResponseDTO:
        """Send an already uploaded file to a chat."""
        raise NotImplementedError

    @abstractmethod
    def request_send_file(self, file_type: RubikaFileType) -> UploadUrlResponseDTO:
        """Reserve an upload URL for a new file."""
        raise NotImplementedError

    @abstractmethod
    def upload_file(self, upload_url: str, filename: str, content: bytes) -> FileIdResponseDTO:
        """Upload file bytes to a URL returned by :meth:`request_send_file`."""
        raise NotImplementedError

    @abstractmethod
    def ban_chat_member(self, chat_id: str, user_id: str) -> None:
        """Remove a user from a group or channel and block re-entry."""
        raise NotImplementedError

    @abstractmethod
    def unban_chat_member(self, chat_id: str, user_id: str) -> None:
        """Lift a ban on a group or channel member."""
        raise NotImplementedError

    @abstractmethod
    def close(self) -> None:
        """Close the underlying HTTP client."""
        raise NotImplementedError


class AsyncRubikaBotPort(ABC):
    """Contract for an asynchronous Rubika messaging bot client.

    Mirrors :class:`RubikaBotPort` with awaitable operations.
    """

    @abstractmethod
    async def get_me(self) -> RubikaBot:
        """Return the profile of the authenticated bot."""
        raise NotImplementedError

    @abstractmethod
    async def send_message(self, request: SendMessageRequestDTO) -> MessageIdResponseDTO:
        """Send a text message, optionally with a keypad and formatting."""
        raise NotImplementedError

    @abstractmethod
    async def send_poll(self, request: SendPollRequestDTO) -> MessageIdResponseDTO:
        """Send a poll to a chat."""
        raise NotImplementedError

    @abstractmethod
    async def send_location(self, request: SendLocationRequestDTO) -> MessageIdResponseDTO:
        """Send a geographic location to a chat."""
        raise NotImplementedError

    @abstractmethod
    async def send_contact(self, request: SendContactRequestDTO) -> MessageIdResponseDTO:
        """Send a contact card to a chat."""
        raise NotImplementedError

    @abstractmethod
    async def get_chat(self, chat_id: str) -> RubikaChat:
        """Return metadata for one chat."""
        raise NotImplementedError

    @abstractmethod
    async def get_updates(self, request: GetUpdatesRequestDTO) -> GetUpdatesResponseDTO:
        """Fetch a batch of updates (long polling)."""
        raise NotImplementedError

    @abstractmethod
    async def forward_message(self, request: ForwardMessageRequestDTO) -> ForwardMessageResponseDTO:
        """Forward a message to another chat."""
        raise NotImplementedError

    @abstractmethod
    async def edit_message_text(self, chat_id: str, message_id: str, text: str) -> None:
        """Replace the text of a message sent by the bot."""
        raise NotImplementedError

    @abstractmethod
    async def edit_message_keypad(self, chat_id: str, message_id: str, inline_keypad: RubikaKeypad) -> None:
        """Replace the inline keypad of a message sent by the bot."""
        raise NotImplementedError

    @abstractmethod
    async def delete_message(self, chat_id: str, message_id: str) -> None:
        """Delete a message."""
        raise NotImplementedError

    @abstractmethod
    async def set_commands(self, request: SetCommandsRequestDTO) -> None:
        """Publish the bot command menu."""
        raise NotImplementedError

    @abstractmethod
    async def update_bot_endpoints(self, request: UpdateBotEndpointsRequestDTO) -> EndpointUpdateResponseDTO:
        """Register a webhook URL for one endpoint type."""
        raise NotImplementedError

    @abstractmethod
    async def edit_chat_keypad(
        self,
        chat_id: str,
        chat_keypad_type: RubikaChatKeypadType,
        chat_keypad: RubikaKeypad | None = None,
    ) -> None:
        """Set or remove the keypad shown below the chat input."""
        raise NotImplementedError

    @abstractmethod
    async def get_file(self, file_id: str) -> FileDownloadResponseDTO:
        """Return a temporary download URL for a file."""
        raise NotImplementedError

    @abstractmethod
    async def send_file(self, request: SendFileRequestDTO) -> MessageIdResponseDTO:
        """Send an already uploaded file to a chat."""
        raise NotImplementedError

    @abstractmethod
    async def request_send_file(self, file_type: RubikaFileType) -> UploadUrlResponseDTO:
        """Reserve an upload URL for a new file."""
        raise NotImplementedError

    @abstractmethod
    async def upload_file(self, upload_url: str, filename: str, content: bytes) -> FileIdResponseDTO:
        """Upload file bytes to a URL returned by :meth:`request_send_file`."""
        raise NotImplementedError

    @abstractmethod
    async def ban_chat_member(self, chat_id: str, user_id: str) -> None:
        """Remove a user from a group or channel and block re-entry."""
        raise NotImplementedError

    @abstractmethod
    async def unban_chat_member(self, chat_id: str, user_id: str) -> None:
        """Lift a ban on a group or channel member."""
        raise NotImplementedError

    @abstractmethod
    async def aclose(self) -> None:
        """Close the underlying HTTP client."""
        raise NotImplementedError
