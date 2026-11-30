"""Bale Messenger Bot API adapter implementations."""

from __future__ import annotations

__lazy_modules__ = ["archipy.configs.base_config"]

import json
import logging
import mimetypes
from http import HTTPStatus
from typing import TYPE_CHECKING, Self, cast

import httpx2
from pydantic import BaseModel, TypeAdapter, ValidationError

from archipy.adapters.bale.ports import AsyncBaleBotPort, BaleBotPort
from archipy.configs.base_config import BaseConfig
from archipy.models.dtos.bale import (
    BaleAnswerCallbackQueryRequestDTO,
    BaleBotCommandDTO,
    BaleChatFullInfoDTO,
    BaleEditMessageTextRequestDTO,
    BaleFileDTO,
    BaleForwardMessageRequestDTO,
    BaleGetUpdatesRequestDTO,
    BaleInputFileDTO,
    BaleMessageDTO,
    BaleMessageIdDTO,
    BaleResponseParametersDTO,
    BaleSendMediaRequestDTO,
    BaleSendMessageRequestDTO,
    BaleSetWebhookRequestDTO,
    BaleUpdateDTO,
    BaleUserDTO,
    BaleWebhookInfoDTO,
)
from archipy.models.dtos.base_dtos import BaseDTO
from archipy.models.errors import (
    BadGatewayError,
    ConfigurationError,
    ConflictError,
    ConnectionTimeoutError,
    InternalError,
    InvalidArgumentError,
    InvalidTokenError,
    NetworkError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitExceededError,
    ServiceUnavailableError,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from archipy.configs.config_template import BaleConfig
    from archipy.models.errors.base_error import BaseError
    from archipy.models.types.bale_types import BaleChatAction

logger = logging.getLogger(__name__)

_API_RESOURCE = "Bale Bot API"

_UPDATE_LIST = TypeAdapter(list[BaleUpdateDTO])
_EDIT_RESULT = TypeAdapter(BaleMessageDTO | bool)
_COMMAND_LIST = TypeAdapter(list[BaleBotCommandDTO])

_MEDIA_OPTIONAL_FIELDS: dict[str, tuple[str, ...]] = {
    "sendPhoto": ("caption", "reply_to_message_id", "message_thread_id", "reply_markup"),
    "sendAudio": ("caption", "reply_to_message_id", "message_thread_id", "reply_markup", "duration", "title"),
    "sendDocument": ("caption", "reply_to_message_id", "message_thread_id", "reply_markup"),
    "sendVideo": (
        "caption",
        "reply_to_message_id",
        "message_thread_id",
        "reply_markup",
        "duration",
        "width",
        "height",
    ),
    "sendAnimation": (
        "caption",
        "reply_to_message_id",
        "message_thread_id",
        "reply_markup",
        "duration",
        "width",
        "height",
    ),
    "sendVoice": ("caption", "reply_to_message_id", "message_thread_id", "reply_markup", "duration"),
}


class _BaleResponseDTO(BaseDTO):
    ok: bool
    result: object | None = None
    description: str | None = None
    error_code: int | None = None
    parameters: BaleResponseParametersDTO | None = None


def _get_proxy(proxies: dict[str, str] | None) -> str | None:
    if proxies is None:
        return None
    return proxies.get("https") or proxies.get("http") or proxies.get("socks5") or proxies.get("socks5h")


def _error_for(status: int, method: str, description: str | None, retry_after: int | None) -> BaseError:
    details: dict[str, object] = {"operation": method, "status_code": status}
    if description:
        details["description"] = description
    if status == HTTPStatus.UNAUTHORIZED:
        return InvalidTokenError(additional_data=details)
    if status == HTTPStatus.FORBIDDEN:
        return PermissionDeniedError(additional_data=details)
    if status == HTTPStatus.NOT_FOUND:
        return NotFoundError(resource_type=_API_RESOURCE, additional_data=details)
    if status == HTTPStatus.CONFLICT:
        return ConflictError(resource_type=_API_RESOURCE, additional_data=details)
    if status in {420, HTTPStatus.TOO_MANY_REQUESTS}:
        return RateLimitExceededError(
            rate_limit_type=_API_RESOURCE,
            retry_after=retry_after,
            additional_data=details,
        )
    if status >= HTTPStatus.INTERNAL_SERVER_ERROR:
        return ServiceUnavailableError(service=_API_RESOURCE, retry_after=retry_after, additional_data=details)
    if status >= HTTPStatus.BAD_REQUEST:
        return InvalidArgumentError(argument_name="Bale Bot API request", additional_data=details)
    return InternalError(error_code="BALE_API_ERROR", additional_data=details)


def _parse_response(response: httpx2.Response, method: str) -> object:
    try:
        envelope = _BaleResponseDTO.model_validate(response.json())
    except ValueError, ValidationError:
        if response.status_code >= HTTPStatus.BAD_REQUEST:
            raise _error_for(response.status_code, method, None, None) from None
        raise BadGatewayError(
            gateway=_API_RESOURCE,
            additional_data={"operation": method, "reason": "invalid_response"},
        ) from None

    if response.status_code >= HTTPStatus.BAD_REQUEST and envelope.ok:
        raise _error_for(response.status_code, method, envelope.description, None)
    if not envelope.ok:
        retry_after = envelope.parameters.retry_after if envelope.parameters else None
        raise _error_for(
            envelope.error_code or HTTPStatus.INTERNAL_SERVER_ERROR,
            method,
            envelope.description,
            retry_after,
        )
    return envelope.result


def _require_bool(result: object, method: str) -> bool:
    if not isinstance(result, bool):
        raise BadGatewayError(
            gateway=_API_RESOURCE,
            additional_data={"operation": method, "reason": "invalid_response"},
        )
    return result


def _validated_model[ModelT: BaseModel](model: type[ModelT], result: object, method: str) -> ModelT:
    try:
        return model.model_validate(result)
    except ValidationError as e:
        raise BadGatewayError(
            gateway=_API_RESOURCE,
            additional_data={"operation": method, "reason": "invalid_response"},
        ) from e


def _validated[ResultT](adapter: TypeAdapter[ResultT], result: object, method: str) -> ResultT:
    try:
        return adapter.validate_python(result)
    except ValidationError as e:
        raise BadGatewayError(
            gateway=_API_RESOURCE,
            additional_data={"operation": method, "reason": "invalid_response"},
        ) from e


def _dump(model: BaseModel) -> dict[str, object]:
    dumped = model.model_dump(mode="json", by_alias=True, exclude_none=True)
    return cast("dict[str, object]", dumped)


def _multipart_value(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return str(value)


def _multipart_fields(payload: Mapping[str, object]) -> dict[str, str]:
    return {key: _multipart_value(value) for key, value in payload.items()}


def _media_payload(
    method: str,
    field: str,
    request: BaleSendMediaRequestDTO,
) -> tuple[dict[str, object], dict[str, tuple[str, bytes, str]] | None]:
    payload: dict[str, object] = {"chat_id": request.chat_id}
    for name in _MEDIA_OPTIONAL_FIELDS[method]:
        value: object = getattr(request, name)
        if value is None:
            continue
        if isinstance(value, BaseModel):
            value = _dump(value)
        payload[name] = value

    if isinstance(request.media, BaleInputFileDTO):
        mime_type = (
            request.media.mime_type or mimetypes.guess_type(request.media.filename)[0] or "application/octet-stream"
        )
        files = {field: (request.media.filename, request.media.content, mime_type)}
        return payload, files

    payload[field] = request.media
    return payload, None


class BaleBotAdapter(BaleBotPort):
    """Synchronous client for the Bale Messenger Bot API.

    Args:
        config: Optional Bale configuration; defaults to ``BaseConfig.global_config().BALE``.
        transport: Optional httpx transport, useful for custom networking and tests.

    Raises:
        ConfigurationError: If ``BALE.TOKEN`` is not configured.
    """

    def __init__(
        self,
        config: BaleConfig | None = None,
        *,
        transport: httpx2.BaseTransport | None = None,
    ) -> None:
        """Initialize the adapter and its HTTP client."""
        configs = config or BaseConfig.global_config().BALE
        token = configs.TOKEN.get_secret_value().strip() if configs.TOKEN is not None else ""
        if not token:
            raise ConfigurationError(operation="bale", reason="BALE.TOKEN is not configured")

        origin = str(configs.BASE_URL).rstrip("/")
        prefix = "business/bot" if configs.BUSINESS_MODE else "bot"
        self._api_base = f"{origin}/{prefix}{token}"
        self._file_base = f"{origin}/file/bot{token}"
        self._client = httpx2.Client(
            proxy=_get_proxy(configs.PROXIES),
            timeout=configs.TIMEOUT,
            transport=transport,
        )

    def close(self) -> None:
        """Close the underlying HTTP client and release its connections."""
        self._client.close()

    def __enter__(self) -> Self:
        """Enter the context manager.

        Returns:
            Self: This adapter.
        """
        return self

    def __exit__(self, *_: object) -> None:
        """Close the adapter when leaving the context manager."""
        self.close()

    def _request(
        self,
        method: str,
        *,
        json_payload: Mapping[str, object] | None = None,
        data: Mapping[str, str] | None = None,
        files: Mapping[str, tuple[str, bytes, str]] | None = None,
    ) -> object:
        logger.debug("Bale API call: method=%s", method)
        try:
            response = self._client.post(
                f"{self._api_base}/{method}",
                json=json_payload,
                data=data,
                files=files,
            )
        except httpx2.TimeoutException:
            # httpx embeds the request URL (and therefore the token) in its exceptions.
            raise ConnectionTimeoutError(service=_API_RESOURCE, additional_data={"operation": method}) from None
        except httpx2.RequestError:
            raise NetworkError(service=_API_RESOURCE, additional_data={"operation": method}) from None
        return _parse_response(response, method)

    def _download(self, url: str, method: str) -> bytes:
        logger.debug("Bale API call: method=%s", method)
        try:
            response = self._client.get(url)
        except httpx2.TimeoutException:
            raise ConnectionTimeoutError(service=_API_RESOURCE, additional_data={"operation": method}) from None
        except httpx2.RequestError:
            raise NetworkError(service=_API_RESOURCE, additional_data={"operation": method}) from None
        if response.status_code >= HTTPStatus.BAD_REQUEST:
            raise _error_for(response.status_code, method, None, None)
        return response.content

    def _send_media(self, method: str, field: str, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        payload, files = _media_payload(method, field, request)
        if files is None:
            result = self._request(method, json_payload=payload)
        else:
            result = self._request(method, data=_multipart_fields(payload), files=files)
        return _validated_model(BaleMessageDTO, result, method)

    def get_me(self) -> BaleUserDTO:
        """Return the bot identity.

        Returns:
            The bot user.

        Raises:
            InvalidTokenError: If the token is invalid.
            NetworkError: If the Bale API is unreachable.
        """
        return _validated_model(BaleUserDTO, self._request("getMe"), "getMe")

    def get_updates(self, request: BaleGetUpdatesRequestDTO | None = None) -> list[BaleUpdateDTO]:
        """Fetch updates using long polling.

        Args:
            request: Polling options; defaults to ``limit=100`` and ``timeout=0``.

        Returns:
            The updates returned by Bale.
        """
        return _validated(
            _UPDATE_LIST,
            self._request("getUpdates", json_payload=_dump(request or BaleGetUpdatesRequestDTO())),
            "getUpdates",
        )

    def set_webhook(self, request: BaleSetWebhookRequestDTO) -> bool:
        """Register an HTTPS webhook URL.

        Args:
            request: Webhook URL validated against Bale's HTTPS and port rules.

        Returns:
            True when Bale accepts the webhook.
        """
        return _require_bool(self._request("setWebhook", json_payload=_dump(request)), "setWebhook")

    def delete_webhook(self) -> bool:
        """Remove the webhook and return to polling.

        Returns:
            True when Bale removes the webhook.
        """
        return _require_bool(self._request("deleteWebhook"), "deleteWebhook")

    def get_webhook_info(self) -> BaleWebhookInfoDTO:
        """Return the current webhook state.

        Returns:
            Webhook information for the bot.
        """
        return _validated_model(BaleWebhookInfoDTO, self._request("getWebhookInfo"), "getWebhookInfo")

    def get_chat(self, chat_id: int | str) -> BaleChatFullInfoDTO:
        """Return full information about a chat.

        Args:
            chat_id: Chat identifier or channel username.

        Returns:
            Full chat information.
        """
        return _validated_model(
            BaleChatFullInfoDTO, self._request("getChat", json_payload={"chat_id": chat_id}), "getChat"
        )

    def send_message(self, request: BaleSendMessageRequestDTO) -> BaleMessageDTO:
        """Send a text message.

        Args:
            request: Message text, destination, and optional reply markup.

        Returns:
            The sent message.
        """
        return _validated_model(
            BaleMessageDTO, self._request("sendMessage", json_payload=_dump(request)), "sendMessage"
        )

    def forward_message(self, request: BaleForwardMessageRequestDTO) -> BaleMessageDTO:
        """Forward a message without changing its content.

        Args:
            request: Source and destination chat identifiers and the message id.

        Returns:
            The forwarded message.
        """
        return _validated_model(
            BaleMessageDTO, self._request("forwardMessage", json_payload=_dump(request)), "forwardMessage"
        )

    def copy_message(self, request: BaleForwardMessageRequestDTO) -> BaleMessageIdDTO:
        """Copy a message without a link to the original.

        Args:
            request: Source and destination chat identifiers and the message id.

        Returns:
            The identifier of the copied message.
        """
        return _validated_model(
            BaleMessageIdDTO, self._request("copyMessage", json_payload=_dump(request)), "copyMessage"
        )

    def send_photo(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send a photo by ``file_id``, HTTPS URL, or upload.

        Args:
            request: Photo source and delivery options.

        Returns:
            The sent message.
        """
        return self._send_media("sendPhoto", "photo", request)

    def send_audio(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send an audio file by ``file_id``, HTTPS URL, or upload.

        Args:
            request: Audio source and delivery options.

        Returns:
            The sent message.
        """
        return self._send_media("sendAudio", "audio", request)

    def send_document(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send a document by ``file_id``, HTTPS URL, or upload.

        Args:
            request: Document source and delivery options.

        Returns:
            The sent message.
        """
        return self._send_media("sendDocument", "document", request)

    def send_video(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send a video by ``file_id``, HTTPS URL, or upload.

        Args:
            request: Video source and delivery options.

        Returns:
            The sent message.
        """
        return self._send_media("sendVideo", "video", request)

    def send_animation(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send an animation by ``file_id``, HTTPS URL, or upload.

        Args:
            request: Animation source and delivery options.

        Returns:
            The sent message.
        """
        return self._send_media("sendAnimation", "animation", request)

    def send_voice(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send a voice message by ``file_id``, HTTPS URL, or upload.

        Args:
            request: Voice source and delivery options.

        Returns:
            The sent message.
        """
        return self._send_media("sendVoice", "voice", request)

    def send_chat_action(self, chat_id: int | str, action: BaleChatAction) -> bool:
        """Show a typing or upload status in a chat.

        Args:
            chat_id: Destination chat identifier or channel username.
            action: Status to display.

        Returns:
            True when Bale accepts the action.
        """
        payload: dict[str, object] = {"chat_id": chat_id, "action": action.value}
        return _require_bool(self._request("sendChatAction", json_payload=payload), "sendChatAction")

    def get_file(self, file_id: str) -> BaleFileDTO:
        """Return metadata and a temporary download path for a file.

        Args:
            file_id: Identifier of a file stored on Bale servers.

        Returns:
            File metadata including ``file_path``.
        """
        return _validated_model(BaleFileDTO, self._request("getFile", json_payload={"file_id": file_id}), "getFile")

    def download_file(self, file_id: str) -> bytes:
        """Download a file by ``file_id``.

        Args:
            file_id: Identifier of a file stored on Bale servers.

        Returns:
            The file content.

        Raises:
            NotFoundError: If Bale returns no download path for the file.
        """
        file = self.get_file(file_id)
        if not file.file_path:
            raise NotFoundError(resource_type="Bale file", additional_data={"file_id": file_id})
        return self._download(f"{self._file_base}/{file.file_path.lstrip('/')}", "getFile")

    def edit_message_text(self, request: BaleEditMessageTextRequestDTO) -> BaleMessageDTO | bool:
        """Edit the text of a message.

        Args:
            request: Target message, new text, and optional inline keyboard.

        Returns:
            The edited message, or True when Bale reports success without a message.
        """
        return _validated(
            _EDIT_RESULT, self._request("editMessageText", json_payload=_dump(request)), "editMessageText"
        )

    def delete_message(self, chat_id: int | str, message_id: int) -> bool:
        """Delete a message.

        Args:
            chat_id: Chat containing the message.
            message_id: Identifier of the message to delete.

        Returns:
            True when Bale deletes the message.
        """
        payload: dict[str, object] = {"chat_id": chat_id, "message_id": message_id}
        return _require_bool(self._request("deleteMessage", json_payload=payload), "deleteMessage")

    def answer_callback_query(self, request: BaleAnswerCallbackQueryRequestDTO) -> bool:
        """Answer an inline keyboard callback.

        Args:
            request: Callback identifier and optional user-facing notification.

        Returns:
            True when Bale accepts the answer.
        """
        return _require_bool(
            self._request("answerCallbackQuery", json_payload=_dump(request)),
            "answerCallbackQuery",
        )

    def set_my_commands(self, commands: Sequence[BaleBotCommandDTO]) -> bool:
        """Replace the bot command menu.

        Args:
            commands: Commands to expose in Bale clients.

        Returns:
            True when Bale accepts the command list.
        """
        payload = {"commands": [_dump(command) for command in commands]}
        return _require_bool(self._request("setMyCommands", json_payload=payload), "setMyCommands")

    def get_my_commands(self) -> list[BaleBotCommandDTO]:
        """Return the bot command menu.

        Returns:
            The currently configured commands.
        """
        return _validated(_COMMAND_LIST, self._request("getMyCommands"), "getMyCommands")

    def delete_my_commands(self) -> bool:
        """Clear the bot command menu.

        Returns:
            True when Bale clears the commands.
        """
        return _require_bool(self._request("deleteMyCommands"), "deleteMyCommands")


class AsyncBaleBotAdapter(AsyncBaleBotPort):
    """Asynchronous client for the Bale Messenger Bot API.

    Args:
        config: Optional Bale configuration; defaults to ``BaseConfig.global_config().BALE``.
        transport: Optional httpx async transport, useful for custom networking and tests.

    Raises:
        ConfigurationError: If ``BALE.TOKEN`` is not configured.
    """

    def __init__(
        self,
        config: BaleConfig | None = None,
        *,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        """Initialize the async adapter and its HTTP client."""
        configs = config or BaseConfig.global_config().BALE
        token = configs.TOKEN.get_secret_value().strip() if configs.TOKEN is not None else ""
        if not token:
            raise ConfigurationError(operation="bale", reason="BALE.TOKEN is not configured")

        origin = str(configs.BASE_URL).rstrip("/")
        prefix = "business/bot" if configs.BUSINESS_MODE else "bot"
        self._api_base = f"{origin}/{prefix}{token}"
        self._file_base = f"{origin}/file/bot{token}"
        self._client = httpx2.AsyncClient(
            proxy=_get_proxy(configs.PROXIES),
            timeout=configs.TIMEOUT,
            transport=transport,
        )

    async def aclose(self) -> None:
        """Close the underlying HTTP client and release its connections."""
        await self._client.aclose()

    async def __aenter__(self) -> Self:
        """Enter the async context manager.

        Returns:
            Self: This adapter.
        """
        return self

    async def __aexit__(self, *_: object) -> None:
        """Close the adapter when leaving the async context manager."""
        await self.aclose()

    async def _request(
        self,
        method: str,
        *,
        json_payload: Mapping[str, object] | None = None,
        data: Mapping[str, str] | None = None,
        files: Mapping[str, tuple[str, bytes, str]] | None = None,
    ) -> object:
        logger.debug("Bale API call: method=%s", method)
        try:
            response = await self._client.post(
                f"{self._api_base}/{method}",
                json=json_payload,
                data=data,
                files=files,
            )
        except httpx2.TimeoutException:
            # httpx embeds the request URL (and therefore the token) in its exceptions.
            raise ConnectionTimeoutError(service=_API_RESOURCE, additional_data={"operation": method}) from None
        except httpx2.RequestError:
            raise NetworkError(service=_API_RESOURCE, additional_data={"operation": method}) from None
        return _parse_response(response, method)

    async def _download(self, url: str, method: str) -> bytes:
        logger.debug("Bale API call: method=%s", method)
        try:
            response = await self._client.get(url)
        except httpx2.TimeoutException:
            raise ConnectionTimeoutError(service=_API_RESOURCE, additional_data={"operation": method}) from None
        except httpx2.RequestError:
            raise NetworkError(service=_API_RESOURCE, additional_data={"operation": method}) from None
        if response.status_code >= HTTPStatus.BAD_REQUEST:
            raise _error_for(response.status_code, method, None, None)
        return response.content

    async def _send_media(self, method: str, field: str, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        payload, files = _media_payload(method, field, request)
        if files is None:
            result = await self._request(method, json_payload=payload)
        else:
            result = await self._request(method, data=_multipart_fields(payload), files=files)
        return _validated_model(BaleMessageDTO, result, method)

    async def get_me(self) -> BaleUserDTO:
        """Return the bot identity.

        Returns:
            The bot user.

        Raises:
            InvalidTokenError: If the token is invalid.
            NetworkError: If the Bale API is unreachable.
        """
        return _validated_model(BaleUserDTO, await self._request("getMe"), "getMe")

    async def get_updates(self, request: BaleGetUpdatesRequestDTO | None = None) -> list[BaleUpdateDTO]:
        """Fetch updates using long polling.

        Args:
            request: Polling options; defaults to ``limit=100`` and ``timeout=0``.

        Returns:
            The updates returned by Bale.
        """
        return _validated(
            _UPDATE_LIST,
            await self._request("getUpdates", json_payload=_dump(request or BaleGetUpdatesRequestDTO())),
            "getUpdates",
        )

    async def set_webhook(self, request: BaleSetWebhookRequestDTO) -> bool:
        """Register an HTTPS webhook URL.

        Args:
            request: Webhook URL validated against Bale's HTTPS and port rules.

        Returns:
            True when Bale accepts the webhook.
        """
        return _require_bool(await self._request("setWebhook", json_payload=_dump(request)), "setWebhook")

    async def delete_webhook(self) -> bool:
        """Remove the webhook and return to polling.

        Returns:
            True when Bale removes the webhook.
        """
        return _require_bool(await self._request("deleteWebhook"), "deleteWebhook")

    async def get_webhook_info(self) -> BaleWebhookInfoDTO:
        """Return the current webhook state.

        Returns:
            Webhook information for the bot.
        """
        return _validated_model(BaleWebhookInfoDTO, await self._request("getWebhookInfo"), "getWebhookInfo")

    async def get_chat(self, chat_id: int | str) -> BaleChatFullInfoDTO:
        """Return full information about a chat.

        Args:
            chat_id: Chat identifier or channel username.

        Returns:
            Full chat information.
        """
        return _validated_model(
            BaleChatFullInfoDTO,
            await self._request("getChat", json_payload={"chat_id": chat_id}),
            "getChat",
        )

    async def send_message(self, request: BaleSendMessageRequestDTO) -> BaleMessageDTO:
        """Send a text message.

        Args:
            request: Message text, destination, and optional reply markup.

        Returns:
            The sent message.
        """
        return _validated_model(
            BaleMessageDTO, await self._request("sendMessage", json_payload=_dump(request)), "sendMessage"
        )

    async def forward_message(self, request: BaleForwardMessageRequestDTO) -> BaleMessageDTO:
        """Forward a message without changing its content.

        Args:
            request: Source and destination chat identifiers and the message id.

        Returns:
            The forwarded message.
        """
        return _validated_model(
            BaleMessageDTO, await self._request("forwardMessage", json_payload=_dump(request)), "forwardMessage"
        )

    async def copy_message(self, request: BaleForwardMessageRequestDTO) -> BaleMessageIdDTO:
        """Copy a message without a link to the original.

        Args:
            request: Source and destination chat identifiers and the message id.

        Returns:
            The identifier of the copied message.
        """
        return _validated_model(
            BaleMessageIdDTO, await self._request("copyMessage", json_payload=_dump(request)), "copyMessage"
        )

    async def send_photo(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send a photo by ``file_id``, HTTPS URL, or upload.

        Args:
            request: Photo source and delivery options.

        Returns:
            The sent message.
        """
        return await self._send_media("sendPhoto", "photo", request)

    async def send_audio(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send an audio file by ``file_id``, HTTPS URL, or upload.

        Args:
            request: Audio source and delivery options.

        Returns:
            The sent message.
        """
        return await self._send_media("sendAudio", "audio", request)

    async def send_document(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send a document by ``file_id``, HTTPS URL, or upload.

        Args:
            request: Document source and delivery options.

        Returns:
            The sent message.
        """
        return await self._send_media("sendDocument", "document", request)

    async def send_video(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send a video by ``file_id``, HTTPS URL, or upload.

        Args:
            request: Video source and delivery options.

        Returns:
            The sent message.
        """
        return await self._send_media("sendVideo", "video", request)

    async def send_animation(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send an animation by ``file_id``, HTTPS URL, or upload.

        Args:
            request: Animation source and delivery options.

        Returns:
            The sent message.
        """
        return await self._send_media("sendAnimation", "animation", request)

    async def send_voice(self, request: BaleSendMediaRequestDTO) -> BaleMessageDTO:
        """Send a voice message by ``file_id``, HTTPS URL, or upload.

        Args:
            request: Voice source and delivery options.

        Returns:
            The sent message.
        """
        return await self._send_media("sendVoice", "voice", request)

    async def send_chat_action(self, chat_id: int | str, action: BaleChatAction) -> bool:
        """Show a typing or upload status in a chat.

        Args:
            chat_id: Destination chat identifier or channel username.
            action: Status to display.

        Returns:
            True when Bale accepts the action.
        """
        payload: dict[str, object] = {"chat_id": chat_id, "action": action.value}
        return _require_bool(await self._request("sendChatAction", json_payload=payload), "sendChatAction")

    async def get_file(self, file_id: str) -> BaleFileDTO:
        """Return metadata and a temporary download path for a file.

        Args:
            file_id: Identifier of a file stored on Bale servers.

        Returns:
            File metadata including ``file_path``.
        """
        return _validated_model(
            BaleFileDTO, await self._request("getFile", json_payload={"file_id": file_id}), "getFile"
        )

    async def download_file(self, file_id: str) -> bytes:
        """Download a file by ``file_id``.

        Args:
            file_id: Identifier of a file stored on Bale servers.

        Returns:
            The file content.

        Raises:
            NotFoundError: If Bale returns no download path for the file.
        """
        file = await self.get_file(file_id)
        if not file.file_path:
            raise NotFoundError(resource_type="Bale file", additional_data={"file_id": file_id})
        return await self._download(f"{self._file_base}/{file.file_path.lstrip('/')}", "getFile")

    async def edit_message_text(self, request: BaleEditMessageTextRequestDTO) -> BaleMessageDTO | bool:
        """Edit the text of a message.

        Args:
            request: Target message, new text, and optional inline keyboard.

        Returns:
            The edited message, or True when Bale reports success without a message.
        """
        return _validated(
            _EDIT_RESULT, await self._request("editMessageText", json_payload=_dump(request)), "editMessageText"
        )

    async def delete_message(self, chat_id: int | str, message_id: int) -> bool:
        """Delete a message.

        Args:
            chat_id: Chat containing the message.
            message_id: Identifier of the message to delete.

        Returns:
            True when Bale deletes the message.
        """
        payload: dict[str, object] = {"chat_id": chat_id, "message_id": message_id}
        return _require_bool(await self._request("deleteMessage", json_payload=payload), "deleteMessage")

    async def answer_callback_query(self, request: BaleAnswerCallbackQueryRequestDTO) -> bool:
        """Answer an inline keyboard callback.

        Args:
            request: Callback identifier and optional user-facing notification.

        Returns:
            True when Bale accepts the answer.
        """
        return _require_bool(
            await self._request("answerCallbackQuery", json_payload=_dump(request)),
            "answerCallbackQuery",
        )

    async def set_my_commands(self, commands: Sequence[BaleBotCommandDTO]) -> bool:
        """Replace the bot command menu.

        Args:
            commands: Commands to expose in Bale clients.

        Returns:
            True when Bale accepts the command list.
        """
        payload = {"commands": [_dump(command) for command in commands]}
        return _require_bool(await self._request("setMyCommands", json_payload=payload), "setMyCommands")

    async def get_my_commands(self) -> list[BaleBotCommandDTO]:
        """Return the bot command menu.

        Returns:
            The currently configured commands.
        """
        return _validated(_COMMAND_LIST, await self._request("getMyCommands"), "getMyCommands")

    async def delete_my_commands(self) -> bool:
        """Clear the bot command menu.

        Returns:
            True when Bale clears the commands.
        """
        return _require_bool(await self._request("deleteMyCommands"), "deleteMyCommands")
