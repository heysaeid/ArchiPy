"""Telegram Bot API adapter implementation."""

from __future__ import annotations

__lazy_modules__ = ["archipy.configs.base_config"]

import json
import logging
import mimetypes
import urllib.parse
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING, NoReturn, Self, TypeVar, cast, override

import httpx2
from pydantic import BaseModel, ValidationError

from archipy.adapters.telegram.ports import TelegramBotPort
from archipy.configs.base_config import BaseConfig
from archipy.configs.config_template import TelegramConfig
from archipy.models.dtos.telegram import (
    TelegramFileDTO,
    TelegramMessageDTO,
    TelegramUpdateDTO,
    TelegramUserDTO,
    TelegramWebhookInfoDTO,
)
from archipy.models.errors import (
    BadGatewayError,
    ConfigurationError,
    ConflictError,
    ConnectionTimeoutError,
    FileTooLargeError,
    InvalidArgumentError,
    InvalidTokenError,
    NetworkError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitExceededError,
    ServiceUnavailableError,
)

if TYPE_CHECKING:
    from collections.abc import Mapping
    from types import TracebackType

    from archipy.models.types.telegram_types import (
        TelegramChatAction,
        TelegramChatId,
        TelegramJsonValue,
        TelegramParseMode,
    )

MAX_WEBHOOK_CERTIFICATE_SIZE = 3 * 1024 * 1024
MAX_LONG_POLL_TIMEOUT = 50
MAX_UPDATES_PER_REQUEST = 100
MAX_WEBHOOK_SECRET_LENGTH = 256

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


def _raise_configuration(operation: str, reason: str) -> NoReturn:
    """Raise a configuration error for an invalid adapter setting."""
    raise ConfigurationError(operation=operation, reason=reason)


def _get_proxy(proxies: dict[str, str] | None) -> str | None:
    """Pick the first configured proxy, preferring HTTPS then SOCKS."""
    if proxies is None:
        return None
    return proxies.get("https") or proxies.get("http") or proxies.get("socks5") or proxies.get("socks5h")


def _encode_form_value(value: TelegramJsonValue) -> str:
    """Encode a JSON value as a multipart form field."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        return value
    if isinstance(value, int | float):
        return str(value)
    return json.dumps(value, ensure_ascii=False)


class TelegramBotAdapter(TelegramBotPort):
    """Telegram Bot API adapter using ``httpx2``.

    The adapter talks to the official Bot API (or a self-hosted Bot API
    server), returns typed DTOs, and maps Bot API and transport failures to
    ArchiPy domain errors. Use it as an async context manager so the HTTP
    client is closed deterministically.

    Examples:
        >>> from archipy.adapters.telegram.adapters import TelegramBotAdapter
        >>>
        >>> async with TelegramBotAdapter() as bot:
        ...     me = await bot.get_me()
        ...     await bot.send_message(me.id, "Hello from ArchiPy")
    """

    def __init__(
        self,
        config: TelegramConfig | None = None,
        *,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        """Initialize the adapter.

        Args:
            config: Optional Telegram configuration. If None, the ``TELEGRAM``
                section of the global config is used.
            transport: Optional httpx transport, useful for custom networking and tests.

        Raises:
            ConfigurationError: If the bot token or base URL is missing or invalid.
        """
        self.config = self._resolve_config(config)
        token = self.config.TOKEN.get_secret_value().strip() if self.config.TOKEN else ""
        if not token:
            _raise_configuration("telegram", "TOKEN is not configured")
        base_url = str(self.config.BASE_URL).rstrip("/")
        parsed = urllib.parse.urlsplit(base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            _raise_configuration("telegram", "BASE_URL must be an HTTP(S) URL")
        self._api_url = f"{base_url}/bot{token}"
        self._file_url = f"{base_url}/file/bot{token}"
        verify = self.config.CA_BUNDLE if self.config.VERIFY_SSL and self.config.CA_BUNDLE else self.config.VERIFY_SSL
        self._client = httpx2.AsyncClient(
            timeout=httpx2.Timeout(self.config.TIMEOUT),
            verify=verify,
            proxy=_get_proxy(self.config.PROXIES),
            transport=transport,
            limits=httpx2.Limits(
                max_connections=self.config.MAX_CONNECTIONS,
                max_keepalive_connections=self.config.MAX_KEEPALIVE_CONNECTIONS,
            ),
            headers={"User-Agent": "archipy-telegram"},
        )

    @staticmethod
    def _resolve_config(config: TelegramConfig | None) -> TelegramConfig:
        """Return the explicit config or the global ``TELEGRAM`` section."""
        if config is not None:
            return config
        telegram_config = getattr(BaseConfig.global_config(), "TELEGRAM", None)
        if not isinstance(telegram_config, TelegramConfig):
            _raise_configuration("telegram", "TELEGRAM configuration is missing")
        return telegram_config

    async def __aenter__(self) -> Self:
        """Enter the async context manager."""
        return self

    async def __aexit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc: BaseException | None,
        _traceback: TracebackType | None,
    ) -> None:
        """Close the HTTP client when leaving the context manager."""
        await self.close()

    @override
    async def get_me(self) -> TelegramUserDTO:
        """Return the bot account.

        Returns:
            The authenticated bot.

        Raises:
            InvalidTokenError: If the bot token is rejected.
            NetworkError: If the Bot API cannot be reached.
        """
        result = await self._call("getMe")
        return self._parse("getMe", result, TelegramUserDTO)

    @override
    async def get_updates(
        self,
        *,
        offset: int | None = None,
        limit: int = 100,
        timeout: int | None = None,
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
        poll_timeout = self.config.LONG_POLL_TIMEOUT if timeout is None else timeout
        if not 0 <= poll_timeout <= MAX_LONG_POLL_TIMEOUT:
            raise InvalidArgumentError(argument_name="timeout")
        if not 1 <= limit <= MAX_UPDATES_PER_REQUEST:
            raise InvalidArgumentError(argument_name="limit")
        payload: dict[str, TelegramJsonValue] = {"limit": limit, "timeout": poll_timeout}
        if offset is not None:
            payload["offset"] = offset
        if allowed_updates:
            payload["allowed_updates"] = allowed_updates
        request_timeout = max(self.config.TIMEOUT, float(poll_timeout) + 10.0)
        result = await self._call("getUpdates", payload, request_timeout=request_timeout)
        if not isinstance(result, list):
            raise BadGatewayError(
                gateway="Telegram",
                additional_data={"operation": "getUpdates", "reason": "invalid_response"},
            )
        return [self._parse("getUpdates", item, TelegramUpdateDTO) for item in result]

    @override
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
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise InvalidArgumentError(argument_name="url")
        if secret_token is not None and not 1 <= len(secret_token) <= MAX_WEBHOOK_SECRET_LENGTH:
            raise InvalidArgumentError(argument_name="secret_token")
        payload: dict[str, TelegramJsonValue] = {"url": url}
        self._add_optional(payload, "secret_token", secret_token)
        self._add_optional(payload, "max_connections", max_connections)
        self._add_optional(payload, "allowed_updates", allowed_updates)
        if drop_pending_updates:
            payload["drop_pending_updates"] = True
        files = self._webhook_certificate(certificate) if certificate is not None else None
        return self._expect_true("setWebhook", await self._call("setWebhook", payload, files=files))

    @override
    async def delete_webhook(self, *, drop_pending_updates: bool = False) -> bool:
        """Remove the bot webhook and switch back to long polling.

        Args:
            drop_pending_updates: Drop updates queued before the webhook was removed.

        Returns:
            True when Telegram accepted the request.
        """
        payload: dict[str, TelegramJsonValue] = {}
        if drop_pending_updates:
            payload["drop_pending_updates"] = True
        return self._expect_true("deleteWebhook", await self._call("deleteWebhook", payload))

    @override
    async def get_webhook_info(self) -> TelegramWebhookInfoDTO:
        """Return the current webhook status.

        Returns:
            Webhook URL, pending update count, and last delivery error.
        """
        result = await self._call("getWebhookInfo")
        return self._parse("getWebhookInfo", result, TelegramWebhookInfoDTO)

    @override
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
        payload: dict[str, TelegramJsonValue] = {"chat_id": chat_id, "text": text}
        self._add_optional(payload, "parse_mode", parse_mode.value if parse_mode else None)
        self._add_optional(payload, "reply_markup", reply_markup)
        self._add_optional(payload, "link_preview_options", link_preview_options)
        if reply_to_message_id is not None:
            payload["reply_parameters"] = {"message_id": reply_to_message_id}
        if disable_notification:
            payload["disable_notification"] = True
        if protect_content:
            payload["protect_content"] = True
        result = await self._call("sendMessage", payload)
        return self._parse("sendMessage", result, TelegramMessageDTO)

    @override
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
        payload: dict[str, TelegramJsonValue] = {
            "chat_id": chat_id,
            "message_id": message_id,
            "text": text,
        }
        self._add_optional(payload, "parse_mode", parse_mode.value if parse_mode else None)
        self._add_optional(payload, "reply_markup", reply_markup)
        self._add_optional(payload, "link_preview_options", link_preview_options)
        result = await self._call("editMessageText", payload)
        return self._parse("editMessageText", result, TelegramMessageDTO)

    @override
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
        payload: dict[str, TelegramJsonValue] = {"chat_id": chat_id, "message_id": message_id}
        return self._expect_true("deleteMessage", await self._call("deleteMessage", payload))

    @override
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
        payload: dict[str, TelegramJsonValue] = {
            "chat_id": chat_id,
            "from_chat_id": from_chat_id,
            "message_id": message_id,
        }
        if disable_notification:
            payload["disable_notification"] = True
        if protect_content:
            payload["protect_content"] = True
        result = await self._call("forwardMessage", payload)
        return self._parse("forwardMessage", result, TelegramMessageDTO)

    @override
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
        payload = self._media_payload(
            chat_id,
            caption,
            parse_mode,
            reply_markup,
            reply_to_message_id,
            disable_notification,
            protect_content,
        )
        files: dict[str, tuple[str, bytes, str]] | None = None
        if isinstance(photo, str):
            payload["photo"] = photo
        else:
            files = {"photo": self._read_upload(photo, "photo.jpg", "photo")}
        if has_spoiler:
            payload["has_spoiler"] = True
        result = await self._call("sendPhoto", payload, files=files)
        return self._parse("sendPhoto", result, TelegramMessageDTO)

    @override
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
        payload = self._media_payload(
            chat_id,
            caption,
            parse_mode,
            reply_markup,
            reply_to_message_id,
            disable_notification,
            protect_content,
        )
        files: dict[str, tuple[str, bytes, str]] | None = None
        if isinstance(document, str):
            payload["document"] = document
        else:
            files = {"document": self._read_upload(document, "document.bin", "document")}
        if disable_content_type_detection:
            payload["disable_content_type_detection"] = True
        result = await self._call("sendDocument", payload, files=files)
        return self._parse("sendDocument", result, TelegramMessageDTO)

    @override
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
        payload: dict[str, TelegramJsonValue] = {"chat_id": chat_id, "action": action.value}
        self._add_optional(payload, "message_thread_id", message_thread_id)
        return self._expect_true("sendChatAction", await self._call("sendChatAction", payload))

    @override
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
        payload: dict[str, TelegramJsonValue] = {"callback_query_id": callback_query_id}
        self._add_optional(payload, "text", text)
        self._add_optional(payload, "url", url)
        self._add_optional(payload, "cache_time", cache_time)
        if show_alert:
            payload["show_alert"] = True
        return self._expect_true("answerCallbackQuery", await self._call("answerCallbackQuery", payload))

    @override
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
        result = await self._call("getFile", {"file_id": file_id})
        return self._parse("getFile", result, TelegramFileDTO)

    @override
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
        logger.debug("Telegram API call: method=downloadFile")
        file = await self.get_file(file_id)
        if not file.file_path:
            raise NotFoundError(
                resource_type="telegram_file",
                additional_data={"file_id": file_id},
            )
        limit = self.config.MAX_DOWNLOAD_SIZE if max_bytes is None else max_bytes
        if limit <= 0:
            raise InvalidArgumentError(argument_name="max_bytes")
        if file.file_size is not None and file.file_size > limit:
            raise FileTooLargeError(file_name=file.file_path, file_size=file.file_size, max_size=limit)
        url = f"{self._file_url}/{urllib.parse.quote(file.file_path, safe='/')}"
        content = bytearray()
        try:
            async with self._client.stream(
                "GET",
                url,
                timeout=httpx2.Timeout(self.config.DOWNLOAD_TIMEOUT),
            ) as response:
                self._raise_for_download_status(response)
                async for chunk in response.aiter_bytes():
                    content.extend(chunk)
                    if len(content) > limit:
                        raise FileTooLargeError(
                            file_name=file.file_path,
                            file_size=len(content),
                            max_size=limit,
                        )
        except httpx2.TimeoutException:
            # httpx embeds the request URL (and therefore the token) in its exceptions.
            raise ConnectionTimeoutError(
                service="Telegram",
                timeout=int(self.config.DOWNLOAD_TIMEOUT),
                additional_data={"operation": "downloadFile"},
            ) from None
        except httpx2.TransportError:
            raise NetworkError(service="Telegram", additional_data={"operation": "downloadFile"}) from None
        return bytes(content)

    @override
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
        if not method or not method.isascii() or not method[0].isalpha() or not method.isalnum():
            raise InvalidArgumentError(argument_name="method")
        return await self._call(method, payload)

    @override
    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.aclose()

    async def _call(
        self,
        method: str,
        payload: Mapping[str, TelegramJsonValue] | None = None,
        *,
        files: Mapping[str, tuple[str, bytes, str]] | None = None,
        request_timeout: float | None = None,
    ) -> TelegramJsonValue:
        """Call a Bot API method and return its ``result`` value."""
        logger.debug("Telegram API call: method=%s", method)
        url = f"{self._api_url}/{method}"
        timeout = (
            httpx2.Timeout(request_timeout) if request_timeout is not None else httpx2.Timeout(self.config.TIMEOUT)
        )
        try:
            if files:
                data = {key: _encode_form_value(value) for key, value in (payload or {}).items()}
                response = await self._client.post(url, data=data, files=files, timeout=timeout)
            else:
                response = await self._client.post(url, json=dict(payload or {}), timeout=timeout)
        except httpx2.TimeoutException:
            # httpx embeds the request URL (and therefore the token) in its exceptions.
            raise ConnectionTimeoutError(
                service="Telegram",
                timeout=int(self.config.TIMEOUT),
                additional_data={"operation": method},
            ) from None
        except httpx2.TransportError:
            raise NetworkError(service="Telegram", additional_data={"operation": method}) from None
        return self._decode_response(method, response)

    def _decode_response(self, method: str, response: httpx2.Response) -> TelegramJsonValue:
        """Decode a Bot API response or raise a mapped domain error."""
        try:
            raw = cast("object", response.json())
        except ValueError as e:
            raise BadGatewayError(
                gateway="Telegram",
                additional_data={"operation": method, "reason": "invalid_json"},
            ) from e
        if not isinstance(raw, dict):
            raise BadGatewayError(
                gateway="Telegram",
                additional_data={"operation": method, "reason": "invalid_response"},
            )
        body = cast("dict[str, object]", raw)
        if body.get("ok") is True:
            return cast("TelegramJsonValue", body.get("result"))
        error_code_value = body.get("error_code")
        error_code = error_code_value if isinstance(error_code_value, int) else response.status_code
        description_value = body.get("description")
        description = description_value if isinstance(description_value, str) else ""
        parameters_value = body.get("parameters")
        parameters = parameters_value if isinstance(parameters_value, dict) else {}
        retry_after_value = parameters.get("retry_after")
        retry_after = retry_after_value if isinstance(retry_after_value, int) else None
        self._raise_api_error(method, error_code, description, retry_after)

    @staticmethod
    def _raise_api_error(
        method: str,
        error_code: int,
        description: str,
        retry_after: int | None,
    ) -> NoReturn:
        """Map a Bot API error to an ArchiPy domain error."""
        details = {
            "operation": method,
            "status_code": error_code,
            "telegram_error_code": error_code,
            "description": description,
        }
        if error_code == HTTPStatus.BAD_REQUEST:
            raise InvalidArgumentError(argument_name=method, additional_data=details)
        if error_code == HTTPStatus.UNAUTHORIZED:
            raise InvalidTokenError(additional_data=details)
        if error_code == HTTPStatus.FORBIDDEN:
            raise PermissionDeniedError(additional_data=details)
        if error_code == HTTPStatus.NOT_FOUND:
            raise NotFoundError(resource_type="telegram", additional_data=details)
        if error_code == HTTPStatus.CONFLICT:
            raise ConflictError(resource_type="telegram", additional_data=details)
        if error_code == HTTPStatus.TOO_MANY_REQUESTS:
            raise RateLimitExceededError(
                rate_limit_type="telegram",
                retry_after=retry_after,
                additional_data=details,
            )
        if error_code >= HTTPStatus.INTERNAL_SERVER_ERROR:
            raise ServiceUnavailableError(
                service="Telegram",
                retry_after=retry_after,
                additional_data=details,
            )
        raise BadGatewayError(gateway="Telegram", additional_data=details)

    def _raise_for_download_status(self, response: httpx2.Response) -> None:
        """Map a non-success file download status to a domain error."""
        status = response.status_code
        if status < HTTPStatus.BAD_REQUEST:
            return
        retry_after_header = response.headers.get("Retry-After")
        retry_after = int(retry_after_header) if retry_after_header and retry_after_header.isdigit() else None
        details = {"operation": "downloadFile", "status_code": status, "telegram_error_code": status}
        if status == HTTPStatus.UNAUTHORIZED:
            raise InvalidTokenError(additional_data=details)
        if status == HTTPStatus.FORBIDDEN:
            raise PermissionDeniedError(additional_data=details)
        if status == HTTPStatus.NOT_FOUND:
            raise NotFoundError(resource_type="telegram_file", additional_data=details)
        if status == HTTPStatus.CONFLICT:
            raise ConflictError(resource_type="telegram", additional_data=details)
        if status == HTTPStatus.TOO_MANY_REQUESTS:
            raise RateLimitExceededError(
                rate_limit_type="telegram",
                retry_after=retry_after,
                additional_data=details,
            )
        if status >= HTTPStatus.INTERNAL_SERVER_ERROR:
            raise ServiceUnavailableError(service="Telegram", retry_after=retry_after, additional_data=details)
        raise BadGatewayError(gateway="Telegram", additional_data=details)

    @staticmethod
    def _parse(method: str, result: object, model: type[T]) -> T:
        """Validate a Bot API result as the given DTO."""
        try:
            return model.model_validate(result)
        except ValidationError as e:
            raise BadGatewayError(
                gateway="Telegram",
                additional_data={"operation": method, "reason": "invalid_response"},
            ) from e

    @staticmethod
    def _expect_true(method: str, result: object) -> bool:
        """Require a boolean ``True`` result from a Bot API method."""
        if result is not True:
            raise BadGatewayError(
                gateway="Telegram",
                additional_data={"operation": method, "reason": "invalid_response"},
            )
        return True

    @staticmethod
    def _add_optional(payload: dict[str, TelegramJsonValue], key: str, value: TelegramJsonValue) -> None:
        """Add a non-None value to a Bot API payload."""
        if value is not None:
            payload[key] = value

    @staticmethod
    def _media_payload(
        chat_id: TelegramChatId,
        caption: str | None,
        parse_mode: TelegramParseMode | None,
        reply_markup: Mapping[str, TelegramJsonValue] | None,
        reply_to_message_id: int | None,
        disable_notification: bool,
        protect_content: bool,
    ) -> dict[str, TelegramJsonValue]:
        """Build the shared payload of media sending methods."""
        payload: dict[str, TelegramJsonValue] = {"chat_id": chat_id}
        TelegramBotAdapter._add_optional(payload, "caption", caption)
        TelegramBotAdapter._add_optional(payload, "parse_mode", parse_mode.value if parse_mode else None)
        TelegramBotAdapter._add_optional(payload, "reply_markup", reply_markup)
        if reply_to_message_id is not None:
            payload["reply_parameters"] = {"message_id": reply_to_message_id}
        if disable_notification:
            payload["disable_notification"] = True
        if protect_content:
            payload["protect_content"] = True
        return payload

    def _read_upload(self, media: Path | bytes, default_name: str, field: str) -> tuple[str, bytes, str]:
        """Read a local upload and enforce ``MAX_UPLOAD_SIZE``."""
        if isinstance(media, Path):
            try:
                size = media.stat().st_size
            except OSError as e:
                raise InvalidArgumentError(
                    argument_name=field,
                    additional_data={"reason": "unreadable_file"},
                ) from e
            if size > self.config.MAX_UPLOAD_SIZE:
                raise FileTooLargeError(
                    file_name=media.name,
                    file_size=size,
                    max_size=self.config.MAX_UPLOAD_SIZE,
                )
            try:
                content = media.read_bytes()
            except OSError as e:
                raise InvalidArgumentError(
                    argument_name=field,
                    additional_data={"reason": "unreadable_file"},
                ) from e
            name = media.name
        else:
            content = media
            name = default_name
            if len(content) > self.config.MAX_UPLOAD_SIZE:
                raise FileTooLargeError(
                    file_name=name,
                    file_size=len(content),
                    max_size=self.config.MAX_UPLOAD_SIZE,
                )
        content_type, _ = mimetypes.guess_type(name)
        return name, content, content_type or "application/octet-stream"

    @staticmethod
    def _webhook_certificate(certificate: Path) -> dict[str, tuple[str, bytes, str]]:
        """Read a webhook certificate upload and enforce the Bot API limit."""
        try:
            content = certificate.read_bytes()
        except OSError as e:
            raise InvalidArgumentError(
                argument_name="certificate",
                additional_data={"reason": "unreadable_file"},
            ) from e
        if len(content) > MAX_WEBHOOK_CERTIFICATE_SIZE:
            raise FileTooLargeError(
                file_name=certificate.name,
                file_size=len(content),
                max_size=MAX_WEBHOOK_CERTIFICATE_SIZE,
            )
        return {"certificate": (certificate.name, content, "application/x-pem-file")}
