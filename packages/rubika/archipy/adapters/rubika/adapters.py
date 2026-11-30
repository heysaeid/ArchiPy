"""Rubika Bot API adapter implementations."""

from __future__ import annotations

__lazy_modules__ = ["archipy.configs.base_config"]

import logging
from collections.abc import Mapping
from http import HTTPStatus
from typing import TYPE_CHECKING, Self
from urllib.parse import quote

import httpx2
from pydantic import BaseModel, ValidationError

from archipy.adapters.rubika.ports import AsyncRubikaBotPort, RubikaBotPort
from archipy.configs.base_config import BaseConfig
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
from archipy.models.errors import (
    BadGatewayError,
    ConfigurationError,
    ConflictError,
    ConnectionTimeoutError,
    FailedPreconditionError,
    InternalError,
    InvalidArgumentError,
    InvalidTokenError,
    NetworkError,
    NotFoundError,
    PermissionDeniedError,
    RateLimitExceededError,
    ServiceUnavailableError,
)
from archipy.models.errors.base_error import BaseError
from archipy.models.types.rubika_types import RubikaChatKeypadType, RubikaFileType

if TYPE_CHECKING:
    from archipy.configs.config_template import RubikaConfig

logger = logging.getLogger(__name__)

_API_OK = "OK"
_API_RESOURCE = "Rubika Bot API"
_UPLOAD_RESOURCE = "Rubika File Upload"


def _get_proxy(proxies: dict[str, str] | None) -> str | None:
    """Pick the first configured proxy, preferring HTTPS then SOCKS."""
    if proxies is None:
        return None
    return proxies.get("https") or proxies.get("http") or proxies.get("socks5") or proxies.get("socks5h")


def _method_url(base_url: str, token: str, method: str) -> str:
    """Build a Bot API method URL without logging the token."""
    return f"{base_url.rstrip('/')}/{quote(token, safe='')}/{method}"


def _payload(model: BaseModel) -> dict[str, object]:
    """Serialize a request DTO, omitting unset optional fields."""
    return dict(model.model_dump(mode="json", exclude_none=True))


def _api_error_details(body: Mapping[str, object]) -> dict[str, object]:
    """Keep the API error envelope fields callers need for diagnostics."""
    details: dict[str, object] = {"api_status": body.get("status")}
    for key in ("error_code", "error_message", "error", "description", "message"):
        if key in body:
            details[key] = body[key]
    return details


def _unwrap(response: httpx2.Response, method: str) -> dict[str, object]:
    """Validate the ``{"status": "OK", "data": ...}`` envelope and return its data."""
    try:
        body = response.json()
    except ValueError as e:
        raise BadGatewayError(
            gateway=_API_RESOURCE,
            additional_data={"operation": method, "reason": "invalid JSON response"},
        ) from e
    if not isinstance(body, Mapping):
        raise BadGatewayError(
            gateway=_API_RESOURCE,
            additional_data={"operation": method, "reason": "response is not an object"},
        )
    if str(body.get("status", "")).upper() != _API_OK:
        raise FailedPreconditionError(additional_data={"operation": method, **_api_error_details(body)})
    data = body.get("data")
    if data is None:
        return {}
    if not isinstance(data, Mapping):
        raise BadGatewayError(
            gateway=_API_RESOURCE,
            additional_data={"operation": method, "reason": "response data is not an object"},
        )
    return dict(data)


def _validate[ModelT: BaseModel](model: type[ModelT], data: Mapping[str, object], method: str) -> ModelT:
    """Parse an API payload into a DTO, mapping schema drift to a bad gateway error."""
    try:
        return model.model_validate(data)
    except ValidationError as e:
        raise BadGatewayError(
            gateway=_API_RESOURCE,
            additional_data={"operation": method, "reason": "unexpected response shape"},
        ) from e


def _map_status_error(error: httpx2.HTTPStatusError, resource: str, method: str) -> BaseError:
    """Map an HTTP error from Rubika to an ArchiPy error."""
    status_code = error.response.status_code
    retry_after_header = error.response.headers.get("Retry-After")
    retry_after = int(retry_after_header) if retry_after_header and retry_after_header.isdigit() else None
    details: dict[str, object] = {"operation": method, "status_code": status_code}
    if status_code == HTTPStatus.UNAUTHORIZED:
        return InvalidTokenError(additional_data=details)
    if status_code == HTTPStatus.FORBIDDEN:
        return PermissionDeniedError(additional_data=details)
    if status_code == HTTPStatus.NOT_FOUND:
        return NotFoundError(resource_type=resource, additional_data=details)
    if status_code == HTTPStatus.CONFLICT:
        return ConflictError(resource_type=resource, additional_data=details)
    if status_code == HTTPStatus.TOO_MANY_REQUESTS:
        return RateLimitExceededError(
            rate_limit_type=resource,
            retry_after=retry_after,
            additional_data=details,
        )
    if status_code >= HTTPStatus.INTERNAL_SERVER_ERROR:
        return ServiceUnavailableError(service=resource, retry_after=retry_after, additional_data=details)
    if HTTPStatus.BAD_REQUEST <= status_code < HTTPStatus.INTERNAL_SERVER_ERROR:
        return InvalidArgumentError(argument_name=resource, additional_data=details)
    return InternalError(additional_data=details)


def _bot_payload(data: Mapping[str, object]) -> Mapping[str, object]:
    """Accept both the documented ``{"bot": ...}`` envelope and a bare bot object."""
    bot = data.get("bot")
    return bot if isinstance(bot, Mapping) else data


def _chat_payload(data: Mapping[str, object]) -> Mapping[str, object]:
    """Accept both the documented ``{"chat": ...}`` envelope and a bare chat object."""
    chat = data.get("chat")
    return chat if isinstance(chat, Mapping) else data


class RubikaBotAdapter(RubikaBotPort):
    """Synchronous client for the Rubika Bot API.

    Settings come from ``RUBIKA`` in the global config unless a config object
    is passed explicitly. The token is required; the adapter never logs it.
    """

    def __init__(
        self,
        config: RubikaConfig | None = None,
        *,
        transport: httpx2.BaseTransport | None = None,
    ) -> None:
        """Initialize the adapter.

        Args:
            config: Optional Rubika configuration; defaults to the global config.
            transport: Optional httpx transport, useful for custom networking and tests.

        Raises:
            ConfigurationError: If the bot token is missing.
        """
        configs = config or BaseConfig.global_config().RUBIKA
        token = configs.TOKEN.get_secret_value().strip() if configs.TOKEN is not None else ""
        if not token:
            raise ConfigurationError(operation="rubika", reason="RUBIKA.TOKEN is not configured")
        self._token = token
        self._base_url = str(configs.BASE_URL)
        self._client = httpx2.Client(proxy=_get_proxy(configs.PROXIES), timeout=configs.TIMEOUT, transport=transport)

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

    def _post(self, method: str, payload: Mapping[str, object] | None = None) -> dict[str, object]:
        """Call one Bot API method and return the unwrapped data object."""
        logger.debug("Rubika API call: method=%s", method)
        url = _method_url(self._base_url, self._token, method)
        try:
            response = self._client.post(url, json=payload or {})
            response.raise_for_status()
            return _unwrap(response, method)
        except httpx2.HTTPStatusError as e:
            # httpx embeds the request URL (and therefore the token) in this exception's message.
            raise _map_status_error(e, _API_RESOURCE, method) from None
        except httpx2.TimeoutException:
            raise ConnectionTimeoutError(service=_API_RESOURCE, additional_data={"operation": method}) from None
        except httpx2.RequestError:
            raise NetworkError(service=_API_RESOURCE, additional_data={"operation": method}) from None
        except BaseError:
            raise
        except Exception as e:
            raise InternalError(additional_data={"operation": method}) from e

    def get_me(self) -> RubikaBot:
        """Return the profile of the authenticated bot."""
        return _validate(RubikaBot, _bot_payload(self._post("getMe")), "getMe")

    def send_message(self, request: SendMessageRequestDTO) -> MessageIdResponseDTO:
        """Send a text message, optionally with a keypad and formatting."""
        return _validate(MessageIdResponseDTO, self._post("sendMessage", _payload(request)), "sendMessage")

    def send_poll(self, request: SendPollRequestDTO) -> MessageIdResponseDTO:
        """Send a poll to a chat."""
        return _validate(MessageIdResponseDTO, self._post("sendPoll", _payload(request)), "sendPoll")

    def send_location(self, request: SendLocationRequestDTO) -> MessageIdResponseDTO:
        """Send a geographic location to a chat."""
        return _validate(MessageIdResponseDTO, self._post("sendLocation", _payload(request)), "sendLocation")

    def send_contact(self, request: SendContactRequestDTO) -> MessageIdResponseDTO:
        """Send a contact card to a chat."""
        return _validate(MessageIdResponseDTO, self._post("sendContact", _payload(request)), "sendContact")

    def get_chat(self, chat_id: str) -> RubikaChat:
        """Return metadata for one chat."""
        return _validate(RubikaChat, _chat_payload(self._post("getChat", {"chat_id": chat_id})), "getChat")

    def get_updates(self, request: GetUpdatesRequestDTO) -> GetUpdatesResponseDTO:
        """Fetch a batch of updates (long polling)."""
        return _validate(GetUpdatesResponseDTO, self._post("getUpdates", _payload(request)), "getUpdates")

    def forward_message(self, request: ForwardMessageRequestDTO) -> ForwardMessageResponseDTO:
        """Forward a message to another chat."""
        return _validate(
            ForwardMessageResponseDTO,
            self._post("forwardMessage", _payload(request)),
            "forwardMessage",
        )

    def edit_message_text(self, chat_id: str, message_id: str, text: str) -> None:
        """Replace the text of a message sent by the bot."""
        self._post("editMessageText", {"chat_id": chat_id, "message_id": message_id, "text": text})

    def edit_message_keypad(self, chat_id: str, message_id: str, inline_keypad: RubikaKeypad) -> None:
        """Replace the inline keypad of a message sent by the bot."""
        self._post(
            "editMessageKeypad",
            {
                "chat_id": chat_id,
                "message_id": message_id,
                "inline_keypad": inline_keypad.model_dump(mode="json", exclude_none=True),
            },
        )

    def delete_message(self, chat_id: str, message_id: str) -> None:
        """Delete a message."""
        self._post("deleteMessage", {"chat_id": chat_id, "message_id": message_id})

    def set_commands(self, request: SetCommandsRequestDTO) -> None:
        """Publish the bot command menu."""
        self._post("setCommands", _payload(request))

    def update_bot_endpoints(self, request: UpdateBotEndpointsRequestDTO) -> EndpointUpdateResponseDTO:
        """Register a webhook URL for one endpoint type."""
        return _validate(
            EndpointUpdateResponseDTO,
            self._post("updateBotEndpoints", _payload(request)),
            "updateBotEndpoints",
        )

    def edit_chat_keypad(
        self,
        chat_id: str,
        chat_keypad_type: RubikaChatKeypadType,
        chat_keypad: RubikaKeypad | None = None,
    ) -> None:
        """Set or remove the keypad shown below the chat input.

        Raises:
            InvalidArgumentError: If a new keypad is requested without a keypad payload.
        """
        payload: dict[str, object] = {"chat_id": chat_id, "chat_keypad_type": chat_keypad_type.value}
        if chat_keypad_type == RubikaChatKeypadType.NEW:
            if chat_keypad is None:
                raise InvalidArgumentError(argument_name="chat_keypad")
            payload["chat_keypad"] = chat_keypad.model_dump(mode="json", exclude_none=True)
        self._post("editChatKeypad", payload)

    def get_file(self, file_id: str) -> FileDownloadResponseDTO:
        """Return a temporary download URL for a file."""
        return _validate(FileDownloadResponseDTO, self._post("getFile", {"file_id": file_id}), "getFile")

    def send_file(self, request: SendFileRequestDTO) -> MessageIdResponseDTO:
        """Send an already uploaded file to a chat."""
        return _validate(MessageIdResponseDTO, self._post("sendFile", _payload(request)), "sendFile")

    def request_send_file(self, file_type: RubikaFileType) -> UploadUrlResponseDTO:
        """Reserve an upload URL for a new file."""
        return _validate(
            UploadUrlResponseDTO,
            self._post("requestSendFile", {"type": file_type.value}),
            "requestSendFile",
        )

    def upload_file(self, upload_url: str, filename: str, content: bytes) -> FileIdResponseDTO:
        """Upload file bytes to a URL returned by :meth:`request_send_file`.

        Raises:
            InvalidArgumentError: If the upload URL or filename is empty.
            ConnectionTimeoutError: If the upload host times out.
            NetworkError: If the upload host is unreachable.
            FailedPreconditionError: If Rubika rejects the upload.
            BadGatewayError: If the upload response is malformed.
        """
        if not upload_url:
            raise InvalidArgumentError(argument_name="upload_url")
        if not filename:
            raise InvalidArgumentError(argument_name="filename")
        logger.debug("Rubika API call: method=uploadFile")
        try:
            response = self._client.post(upload_url, files={"file": (filename, content, "application/octet-stream")})
            response.raise_for_status()
            return _validate(FileIdResponseDTO, _unwrap(response, "uploadFile"), "uploadFile")
        except httpx2.HTTPStatusError as e:
            raise _map_status_error(e, _UPLOAD_RESOURCE, "uploadFile") from None
        except httpx2.TimeoutException:
            raise ConnectionTimeoutError(
                service=_UPLOAD_RESOURCE, additional_data={"operation": "uploadFile"}
            ) from None
        except httpx2.RequestError:
            raise NetworkError(service=_UPLOAD_RESOURCE, additional_data={"operation": "uploadFile"}) from None
        except BaseError:
            raise
        except Exception as e:
            raise InternalError(additional_data={"method": "uploadFile"}) from e

    def ban_chat_member(self, chat_id: str, user_id: str) -> None:
        """Remove a user from a group or channel and block re-entry."""
        self._post("banChatMember", {"chat_id": chat_id, "user_id": user_id})

    def unban_chat_member(self, chat_id: str, user_id: str) -> None:
        """Lift a ban on a group or channel member."""
        self._post("unbanChatMember", {"chat_id": chat_id, "user_id": user_id})


class AsyncRubikaBotAdapter(AsyncRubikaBotPort):
    """Asynchronous client for the Rubika Bot API.

    Settings come from ``RUBIKA`` in the global config unless a config object
    is passed explicitly. The token is required; the adapter never logs it.
    """

    def __init__(
        self,
        config: RubikaConfig | None = None,
        *,
        transport: httpx2.AsyncBaseTransport | None = None,
    ) -> None:
        """Initialize the adapter.

        Args:
            config: Optional Rubika configuration; defaults to the global config.
            transport: Optional httpx async transport, useful for custom networking and tests.

        Raises:
            ConfigurationError: If the bot token is missing.
        """
        configs = config or BaseConfig.global_config().RUBIKA
        token = configs.TOKEN.get_secret_value().strip() if configs.TOKEN is not None else ""
        if not token:
            raise ConfigurationError(operation="rubika", reason="RUBIKA.TOKEN is not configured")
        self._token = token
        self._base_url = str(configs.BASE_URL)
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

    async def _post(self, method: str, payload: Mapping[str, object] | None = None) -> dict[str, object]:
        """Call one Bot API method and return the unwrapped data object."""
        logger.debug("Rubika API call: method=%s", method)
        url = _method_url(self._base_url, self._token, method)
        try:
            response = await self._client.post(url, json=payload or {})
            response.raise_for_status()
            return _unwrap(response, method)
        except httpx2.HTTPStatusError as e:
            # httpx embeds the request URL (and therefore the token) in this exception's message.
            raise _map_status_error(e, _API_RESOURCE, method) from None
        except httpx2.TimeoutException:
            raise ConnectionTimeoutError(service=_API_RESOURCE, additional_data={"operation": method}) from None
        except httpx2.RequestError:
            raise NetworkError(service=_API_RESOURCE, additional_data={"operation": method}) from None
        except BaseError:
            raise
        except Exception as e:
            raise InternalError(additional_data={"operation": method}) from e

    async def get_me(self) -> RubikaBot:
        """Return the profile of the authenticated bot."""
        return _validate(RubikaBot, _bot_payload(await self._post("getMe")), "getMe")

    async def send_message(self, request: SendMessageRequestDTO) -> MessageIdResponseDTO:
        """Send a text message, optionally with a keypad and formatting."""
        return _validate(MessageIdResponseDTO, await self._post("sendMessage", _payload(request)), "sendMessage")

    async def send_poll(self, request: SendPollRequestDTO) -> MessageIdResponseDTO:
        """Send a poll to a chat."""
        return _validate(MessageIdResponseDTO, await self._post("sendPoll", _payload(request)), "sendPoll")

    async def send_location(self, request: SendLocationRequestDTO) -> MessageIdResponseDTO:
        """Send a geographic location to a chat."""
        return _validate(MessageIdResponseDTO, await self._post("sendLocation", _payload(request)), "sendLocation")

    async def send_contact(self, request: SendContactRequestDTO) -> MessageIdResponseDTO:
        """Send a contact card to a chat."""
        return _validate(MessageIdResponseDTO, await self._post("sendContact", _payload(request)), "sendContact")

    async def get_chat(self, chat_id: str) -> RubikaChat:
        """Return metadata for one chat."""
        return _validate(
            RubikaChat,
            _chat_payload(await self._post("getChat", {"chat_id": chat_id})),
            "getChat",
        )

    async def get_updates(self, request: GetUpdatesRequestDTO) -> GetUpdatesResponseDTO:
        """Fetch a batch of updates (long polling)."""
        return _validate(GetUpdatesResponseDTO, await self._post("getUpdates", _payload(request)), "getUpdates")

    async def forward_message(self, request: ForwardMessageRequestDTO) -> ForwardMessageResponseDTO:
        """Forward a message to another chat."""
        return _validate(
            ForwardMessageResponseDTO,
            await self._post("forwardMessage", _payload(request)),
            "forwardMessage",
        )

    async def edit_message_text(self, chat_id: str, message_id: str, text: str) -> None:
        """Replace the text of a message sent by the bot."""
        await self._post("editMessageText", {"chat_id": chat_id, "message_id": message_id, "text": text})

    async def edit_message_keypad(self, chat_id: str, message_id: str, inline_keypad: RubikaKeypad) -> None:
        """Replace the inline keypad of a message sent by the bot."""
        await self._post(
            "editMessageKeypad",
            {
                "chat_id": chat_id,
                "message_id": message_id,
                "inline_keypad": inline_keypad.model_dump(mode="json", exclude_none=True),
            },
        )

    async def delete_message(self, chat_id: str, message_id: str) -> None:
        """Delete a message."""
        await self._post("deleteMessage", {"chat_id": chat_id, "message_id": message_id})

    async def set_commands(self, request: SetCommandsRequestDTO) -> None:
        """Publish the bot command menu."""
        await self._post("setCommands", _payload(request))

    async def update_bot_endpoints(self, request: UpdateBotEndpointsRequestDTO) -> EndpointUpdateResponseDTO:
        """Register a webhook URL for one endpoint type."""
        return _validate(
            EndpointUpdateResponseDTO,
            await self._post("updateBotEndpoints", _payload(request)),
            "updateBotEndpoints",
        )

    async def edit_chat_keypad(
        self,
        chat_id: str,
        chat_keypad_type: RubikaChatKeypadType,
        chat_keypad: RubikaKeypad | None = None,
    ) -> None:
        """Set or remove the keypad shown below the chat input.

        Raises:
            InvalidArgumentError: If a new keypad is requested without a keypad payload.
        """
        payload: dict[str, object] = {"chat_id": chat_id, "chat_keypad_type": chat_keypad_type.value}
        if chat_keypad_type == RubikaChatKeypadType.NEW:
            if chat_keypad is None:
                raise InvalidArgumentError(argument_name="chat_keypad")
            payload["chat_keypad"] = chat_keypad.model_dump(mode="json", exclude_none=True)
        await self._post("editChatKeypad", payload)

    async def get_file(self, file_id: str) -> FileDownloadResponseDTO:
        """Return a temporary download URL for a file."""
        return _validate(FileDownloadResponseDTO, await self._post("getFile", {"file_id": file_id}), "getFile")

    async def send_file(self, request: SendFileRequestDTO) -> MessageIdResponseDTO:
        """Send an already uploaded file to a chat."""
        return _validate(MessageIdResponseDTO, await self._post("sendFile", _payload(request)), "sendFile")

    async def request_send_file(self, file_type: RubikaFileType) -> UploadUrlResponseDTO:
        """Reserve an upload URL for a new file."""
        return _validate(
            UploadUrlResponseDTO,
            await self._post("requestSendFile", {"type": file_type.value}),
            "requestSendFile",
        )

    async def upload_file(self, upload_url: str, filename: str, content: bytes) -> FileIdResponseDTO:
        """Upload file bytes to a URL returned by :meth:`request_send_file`.

        Raises:
            InvalidArgumentError: If the upload URL or filename is empty.
            ConnectionTimeoutError: If the upload host times out.
            NetworkError: If the upload host is unreachable.
            FailedPreconditionError: If Rubika rejects the upload.
            BadGatewayError: If the upload response is malformed.
        """
        if not upload_url:
            raise InvalidArgumentError(argument_name="upload_url")
        if not filename:
            raise InvalidArgumentError(argument_name="filename")
        logger.debug("Rubika API call: method=uploadFile")
        try:
            response = await self._client.post(
                upload_url,
                files={"file": (filename, content, "application/octet-stream")},
            )
            response.raise_for_status()
            return _validate(FileIdResponseDTO, _unwrap(response, "uploadFile"), "uploadFile")
        except httpx2.HTTPStatusError as e:
            raise _map_status_error(e, _UPLOAD_RESOURCE, "uploadFile") from None
        except httpx2.TimeoutException:
            raise ConnectionTimeoutError(
                service=_UPLOAD_RESOURCE, additional_data={"operation": "uploadFile"}
            ) from None
        except httpx2.RequestError:
            raise NetworkError(service=_UPLOAD_RESOURCE, additional_data={"operation": "uploadFile"}) from None
        except BaseError:
            raise
        except Exception as e:
            raise InternalError(additional_data={"method": "uploadFile"}) from e

    async def ban_chat_member(self, chat_id: str, user_id: str) -> None:
        """Remove a user from a group or channel and block re-entry."""
        await self._post("banChatMember", {"chat_id": chat_id, "user_id": user_id})

    async def unban_chat_member(self, chat_id: str, user_id: str) -> None:
        """Lift a ban on a group or channel member."""
        await self._post("unbanChatMember", {"chat_id": chat_id, "user_id": user_id})
