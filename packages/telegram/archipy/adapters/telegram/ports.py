"""Port definitions for Telegram Bot API operations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from archipy.models.dtos.telegram_dtos import (
        TelegramFileDTO,
        TelegramMessageDTO,
        TelegramUpdateDTO,
        TelegramUserDTO,
        TelegramWebhookInfoDTO,
    )
    from archipy.models.types.telegram_types import (
        TelegramChatAction,
        TelegramChatId,
        TelegramJsonValue,
        TelegramParseMode,
    )


class TelegramBotPort(ABC):
    """Interface for Telegram Bot API operations.

    The port covers bot identity, update delivery (long polling and webhooks),
    text and media messaging, callback queries, and file downloads. Methods
    return typed DTOs and raise ArchiPy domain errors instead of leaking
    ``httpx2`` or Bot API failures.
    """

    @abstractmethod
    async def get_me(self) -> TelegramUserDTO:
        """Return the bot account.

        Returns:
            The authenticated bot.

        Raises:
            InvalidTokenError: If the bot token is rejected.
            NetworkError: If the Bot API cannot be reached.
        """
        raise NotImplementedError

    @abstractmethod
    async def get_updates(
        self,
        *,
        offset: int | None = None,
        limit: int = 100,
        timeout: int | None = None,  # noqa: ASYNC109 - Bot API parameter name
        allowed_updates: list[str] | None = None,
    ) -> list[TelegramUpdateDTO]:
        """Fetch incoming updates using long polling.

        Args:
            offset: Identifier of the first update to return; earlier updates are acknowledged.
            limit: Maximum number of updates to return, between 1 and 100.
            timeout: Long-poll timeout in seconds, between 0 and 50. Defaults to
                ``TelegramConfig.LONG_POLL_TIMEOUT``.
            allowed_updates: Update types to receive; None receives the Bot API default set.

        Returns:
            Updates ordered by ``update_id``.

        Raises:
            InvalidArgumentError: If ``limit`` or ``timeout`` is outside the Bot API range.
            ConflictError: If a webhook is active or another poller is running.
            RateLimitExceededError: If Telegram asks the bot to slow down.
        """
        raise NotImplementedError

    @abstractmethod
    async def set_webhook(
        self,
        url: str,
        *,
        secret_token: str | None = None,
        max_connections: int | None = None,
        allowed_updates: list[str] | None = None,
        drop_pending_updates: bool = False,
        certificate: Path | None = None,
    ) -> bool:
        """Register a webhook for incoming updates.

        Args:
            url: HTTPS URL Telegram delivers updates to. HTTP is only useful for a local Bot API server.
            secret_token: Secret sent in the ``X-Telegram-Bot-Api-Secret-Token`` header; 1 to 256 characters.
            max_connections: Maximum simultaneous webhook connections, between 1 and 100.
            allowed_updates: Update types to deliver; None delivers the Bot API default set.
            drop_pending_updates: Drop updates queued before the webhook was set.
            certificate: Optional public-key certificate for a self-signed webhook endpoint.

        Returns:
            True when Telegram accepted the webhook.

        Raises:
            InvalidArgumentError: If the URL or certificate is invalid.
            FileTooLargeError: If the certificate exceeds the Bot API limit.
            PermissionDeniedError: If the bot cannot set a webhook.
        """
        raise NotImplementedError

    @abstractmethod
    async def delete_webhook(self, *, drop_pending_updates: bool = False) -> bool:
        """Remove the bot webhook and switch back to long polling.

        Args:
            drop_pending_updates: Drop updates queued before the webhook was removed.

        Returns:
            True when Telegram accepted the request.
        """
        raise NotImplementedError

    @abstractmethod
    async def get_webhook_info(self) -> TelegramWebhookInfoDTO:
        """Return the current webhook status.

        Returns:
            Webhook URL, pending update count, and last delivery error.
        """
        raise NotImplementedError

    @abstractmethod
    async def send_message(
        self,
        chat_id: TelegramChatId,
        text: str,
        *,
        parse_mode: TelegramParseMode | None = None,
        reply_markup: Mapping[str, TelegramJsonValue] | None = None,
        reply_to_message_id: int | None = None,
        disable_notification: bool = False,
        protect_content: bool = False,
        link_preview_options: Mapping[str, TelegramJsonValue] | None = None,
    ) -> TelegramMessageDTO:
        """Send a text message.

        Args:
            chat_id: Target chat identifier or channel username.
            text: Message text, between 1 and 4096 characters.
            parse_mode: Formatting mode for the text.
            reply_markup: Inline keyboard, reply keyboard or other reply markup.
            reply_to_message_id: Message to reply to.
            disable_notification: Send silently.
            protect_content: Prevent forwarding and saving the message.
            link_preview_options: Link preview settings.

        Returns:
            The sent message.

        Raises:
            InvalidArgumentError: If Telegram rejects the message parameters.
            PermissionDeniedError: If the bot cannot post in the chat.
            RateLimitExceededError: If Telegram asks the bot to slow down.
        """
        raise NotImplementedError

    @abstractmethod
    async def edit_message_text(
        self,
        chat_id: TelegramChatId,
        message_id: int,
        text: str,
        *,
        parse_mode: TelegramParseMode | None = None,
        reply_markup: Mapping[str, TelegramJsonValue] | None = None,
        link_preview_options: Mapping[str, TelegramJsonValue] | None = None,
    ) -> TelegramMessageDTO:
        """Edit the text of a message sent by the bot.

        Args:
            chat_id: Chat containing the message.
            message_id: Message to edit.
            text: New message text.
            parse_mode: Formatting mode for the text.
            reply_markup: New reply markup.
            link_preview_options: New link preview settings.

        Returns:
            The edited message.

        Raises:
            InvalidArgumentError: If the message cannot be edited or the text is unchanged.
            NotFoundError: If the message does not exist.
            PermissionDeniedError: If the bot did not send the message.
        """
        raise NotImplementedError

    @abstractmethod
    async def delete_message(self, chat_id: TelegramChatId, message_id: int) -> bool:
        """Delete a message.

        Args:
            chat_id: Chat containing the message.
            message_id: Message to delete.

        Returns:
            True when Telegram deleted the message.

        Raises:
            InvalidArgumentError: If the message is too old or otherwise cannot be deleted.
            NotFoundError: If the message does not exist.
            PermissionDeniedError: If the bot cannot delete the message.
        """
        raise NotImplementedError

    @abstractmethod
    async def forward_message(
        self,
        chat_id: TelegramChatId,
        from_chat_id: TelegramChatId,
        message_id: int,
        *,
        disable_notification: bool = False,
        protect_content: bool = False,
    ) -> TelegramMessageDTO:
        """Forward a message to another chat.

        Args:
            chat_id: Target chat identifier or channel username.
            from_chat_id: Chat containing the original message.
            message_id: Original message identifier.
            disable_notification: Forward silently.
            protect_content: Prevent forwarding and saving the forwarded message.

        Returns:
            The forwarded message.

        Raises:
            InvalidArgumentError: If Telegram rejects the message parameters.
            NotFoundError: If the original message does not exist.
            PermissionDeniedError: If the bot cannot read or post in either chat.
        """
        raise NotImplementedError

    @abstractmethod
    async def send_photo(
        self,
        chat_id: TelegramChatId,
        photo: str | Path | bytes,
        *,
        caption: str | None = None,
        parse_mode: TelegramParseMode | None = None,
        reply_markup: Mapping[str, TelegramJsonValue] | None = None,
        reply_to_message_id: int | None = None,
        disable_notification: bool = False,
        protect_content: bool = False,
        has_spoiler: bool = False,
    ) -> TelegramMessageDTO:
        """Send a photo.

        Args:
            chat_id: Target chat identifier or channel username.
            photo: A file identifier, URL, local ``Path``, or raw image bytes.
            caption: Optional photo caption.
            parse_mode: Formatting mode for the caption.
            reply_markup: Inline keyboard, reply keyboard or other reply markup.
            reply_to_message_id: Message to reply to.
            disable_notification: Send silently.
            protect_content: Prevent forwarding and saving the photo.
            has_spoiler: Cover the photo with a spoiler animation.

        Returns:
            The sent message.

        Raises:
            InvalidArgumentError: If the photo cannot be read or Telegram rejects the parameters.
            FileTooLargeError: If the local upload exceeds ``MAX_UPLOAD_SIZE``.
            RateLimitExceededError: If Telegram asks the bot to slow down.
        """
        raise NotImplementedError

    @abstractmethod
    async def send_document(
        self,
        chat_id: TelegramChatId,
        document: str | Path | bytes,
        *,
        caption: str | None = None,
        parse_mode: TelegramParseMode | None = None,
        reply_markup: Mapping[str, TelegramJsonValue] | None = None,
        reply_to_message_id: int | None = None,
        disable_notification: bool = False,
        protect_content: bool = False,
        disable_content_type_detection: bool = False,
    ) -> TelegramMessageDTO:
        """Send a general file.

        Args:
            chat_id: Target chat identifier or channel username.
            document: A file identifier, URL, local ``Path``, or raw file bytes.
            caption: Optional document caption.
            parse_mode: Formatting mode for the caption.
            reply_markup: Inline keyboard, reply keyboard or other reply markup.
            reply_to_message_id: Message to reply to.
            disable_notification: Send silently.
            protect_content: Prevent forwarding and saving the document.
            disable_content_type_detection: Send the file as a generic document.

        Returns:
            The sent message.

        Raises:
            InvalidArgumentError: If the document cannot be read or Telegram rejects the parameters.
            FileTooLargeError: If the local upload exceeds ``MAX_UPLOAD_SIZE``.
            RateLimitExceededError: If Telegram asks the bot to slow down.
        """
        raise NotImplementedError

    @abstractmethod
    async def send_chat_action(
        self,
        chat_id: TelegramChatId,
        action: TelegramChatAction,
        *,
        message_thread_id: int | None = None,
    ) -> bool:
        """Show a chat action such as "typing".

        Args:
            chat_id: Target chat identifier or channel username.
            action: Action to show.
            message_thread_id: Forum topic thread identifier.

        Returns:
            True when Telegram accepted the action.
        """
        raise NotImplementedError

    @abstractmethod
    async def answer_callback_query(
        self,
        callback_query_id: str,
        *,
        text: str | None = None,
        show_alert: bool = False,
        url: str | None = None,
        cache_time: int | None = None,
    ) -> bool:
        """Answer a callback query from an inline keyboard.

        Args:
            callback_query_id: Identifier from ``TelegramCallbackQueryDTO.id``.
            text: Notification text.
            show_alert: Show the notification as an alert instead of a toast.
            url: URL opened by the user.
            cache_time: Seconds the answer may be cached client-side.

        Returns:
            True when Telegram accepted the answer.
        """
        raise NotImplementedError

    @abstractmethod
    async def get_file(self, file_id: str) -> TelegramFileDTO:
        """Resolve a file identifier to download information.

        Args:
            file_id: File identifier from a message or other Telegram object.

        Returns:
            File metadata including the temporary ``file_path``.

        Raises:
            InvalidArgumentError: If the file identifier is invalid.
            NotFoundError: If the file is no longer available.
        """
        raise NotImplementedError

    @abstractmethod
    async def download_file(self, file_id: str, *, max_bytes: int | None = None) -> bytes:
        """Download a file from the Bot API.

        Args:
            file_id: File identifier from a message or other Telegram object.
            max_bytes: Maximum accepted size in bytes; defaults to ``MAX_DOWNLOAD_SIZE``.

        Returns:
            The downloaded file content.

        Raises:
            InvalidArgumentError: If the file identifier or size limit is invalid.
            FileTooLargeError: If the file exceeds the size limit.
            NotFoundError: If the file is no longer available.
            NetworkError: If the file cannot be downloaded.
        """
        raise NotImplementedError

    @abstractmethod
    async def call_method(
        self,
        method: str,
        payload: Mapping[str, TelegramJsonValue] | None = None,
    ) -> TelegramJsonValue:
        """Call a Bot API method that this port does not wrap.

        Args:
            method: Bot API method name, for example ``setMyCommands``.
            payload: JSON-serializable method parameters.

        Returns:
            The raw ``result`` value of the Bot API response.

        Raises:
            InvalidArgumentError: If the method name is invalid or Telegram rejects the parameters.
            RateLimitExceededError: If Telegram asks the bot to slow down.
        """
        raise NotImplementedError

    @abstractmethod
    async def close(self) -> None:
        """Close the underlying HTTP client."""
        raise NotImplementedError
