"""BDD steps for the Telegram Bot API adapter."""

import json
import threading
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from behave import given, then, when
from pydantic import SecretStr, ValidationError

from archipy.adapters.telegram.adapters import TelegramBotAdapter
from archipy.configs.config_template import TelegramConfig
from archipy.models.errors import (
    BaseError,
    ConfigurationError,
    FileTooLargeError,
    InvalidTokenError,
    NetworkError,
    RateLimitExceededError,
)
from archipy.models.types.telegram_types import TelegramParseMode
from features.test_helpers import get_current_scenario_context


def _store(context, key, value):
    get_current_scenario_context(context).store(key, value)


def _get(context, key, default=None):
    return get_current_scenario_context(context).get(key, default)


def _fake(context):
    fake = _get(context, "telegram_fake")
    if fake is None:
        raise AssertionError("No Telegram bot API fake is configured")
    return fake


def _adapter(context):
    adapter = _get(context, "telegram_adapter")
    if adapter is None:
        raise AssertionError("No Telegram bot adapter is configured")
    return adapter


def _last_request(context, method):
    for request in reversed(_fake(context).requests):
        if request["method"] == method:
            return request
    raise AssertionError(f"The Telegram API never received a {method} request")


def _decode_multipart(content_type, body):
    header = f"Content-Type: {content_type}\r\n\r\n".encode()
    message = BytesParser(policy=policy.default).parsebytes(header + body)
    fields = {}
    files = {}
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        filename = part.get_filename()
        content = part.get_payload(decode=True) or b""
        if filename:
            files[name] = (filename, content, part.get_content_type())
        elif name:
            fields[name] = content.decode("utf-8")
    return fields, files


def _decode_request(content_type, body):
    if not body:
        return {}, {}
    if content_type.startswith("multipart/form-data"):
        return _decode_multipart(content_type, body)
    try:
        return json.loads(body), {}
    except ValueError as error:
        raise AssertionError(f"Telegram fake received an undecodable body: {error}") from error


def _send_json(handler, status, data):
    body = json.dumps(data).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    parameters = data.get("parameters") if isinstance(data, dict) else None
    if isinstance(parameters, dict) and parameters.get("retry_after") is not None:
        handler.send_header("Retry-After", str(parameters["retry_after"]))
    handler.end_headers()
    handler.wfile.write(body)


def _send_bytes(handler, status, content):
    handler.send_response(status)
    handler.send_header("Content-Type", "application/octet-stream")
    handler.send_header("Content-Length", str(len(content)))
    handler.end_headers()
    handler.wfile.write(content)


def _message(message_id, chat_id, text=None, caption=None):
    try:
        chat = int(chat_id)
    except TypeError, ValueError:
        chat = chat_id
    message = {
        "message_id": message_id,
        "date": 1700000000,
        "chat": {"id": chat, "type": "private"},
    }
    if text is not None:
        message["text"] = text
    if caption is not None:
        message["caption"] = caption
    return message


class _FakeTelegramAPI:
    """Small Bot API fake for exercising the HTTP boundary."""

    def __init__(self):
        self.requests = []
        self.errors = {}
        self.reported_files = {
            "doc_1": {
                "file_id": "doc_1",
                "file_unique_id": "doc_1",
                "file_size": 10,
                "file_path": "documents/doc_1.txt",
            },
        }
        self.webhook_url = ""
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), self._make_handler())
        self._server.daemon_threads = True
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    @property
    def base_url(self):
        return f"http://127.0.0.1:{self._server.server_port}"

    def stop(self):
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5)

    def _make_handler(self):
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                fake._handle_post(self)

            def do_GET(self):
                fake._handle_get(self)

            def log_message(self, *args):
                del args

        return Handler

    def _handle_post(self, handler):
        path = urlsplit(handler.path).path
        parts = [part for part in path.split("/") if part]
        if len(parts) < 2 or not parts[0].startswith("bot"):
            handler.send_error(404)
            return
        method = parts[1]
        content_type = handler.headers.get("Content-Type", "")
        length = int(handler.headers.get("Content-Length", "0"))
        payload, files = _decode_request(content_type, handler.rfile.read(length))
        self.requests.append({"method": method, "payload": payload, "files": files})
        error = self.errors.get(method)
        if error is not None:
            status, body = error
            _send_json(handler, status, body)
            return
        if method == "setWebhook":
            self.webhook_url = str(payload.get("url", ""))
        status, body = self._response(method, payload)
        _send_json(handler, status, body)

    def _handle_get(self, handler):
        path = urlsplit(handler.path).path
        parts = [part for part in path.split("/") if part]
        if len(parts) < 3 or parts[0] != "file" or not parts[1].startswith("bot"):
            handler.send_error(404)
            return
        file_path = "/".join(parts[2:])
        content = b"hello file" if file_path.endswith("doc_1.txt") else b"0123456789"
        self.requests.append({"method": "downloadFile", "payload": {"file_path": file_path}, "files": {}})
        _send_bytes(handler, 200, content)

    def _response(self, method, payload):
        if method == "getMe":
            return 200, {
                "ok": True,
                "result": {
                    "id": 42,
                    "is_bot": True,
                    "first_name": "ArchiPy",
                    "username": "archipy_bot",
                },
            }
        if method == "getChat":
            return 200, {
                "ok": True,
                "result": {"id": int(payload.get("chat_id", 0)), "type": "private"},
            }
        if method == "sendMessage":
            return 200, {"ok": True, "result": _message(101, payload.get("chat_id"), text=payload.get("text"))}
        if method == "editMessageText":
            return 200, {
                "ok": True,
                "result": _message(int(payload.get("message_id", 0)), payload.get("chat_id"), text=payload.get("text")),
            }
        if method == "forwardMessage":
            return 200, {"ok": True, "result": _message(102, payload.get("chat_id"), text="forwarded")}
        if method in {"sendPhoto", "sendDocument"}:
            return 200, {
                "ok": True,
                "result": _message(103, payload.get("chat_id"), caption=payload.get("caption")),
            }
        if method == "deleteMessage":
            return 200, {"ok": True, "result": True}
        if method == "getUpdates":
            return 200, {
                "ok": True,
                "result": [
                    {"update_id": 100, "message": _message(200, 100, text="Incoming")},
                    {
                        "update_id": 101,
                        "callback_query": {
                            "id": "cb-1",
                            "from": {"id": 7, "is_bot": False, "first_name": "Ali"},
                            "chat_instance": "instance-1",
                            "data": "yes",
                        },
                    },
                ],
            }
        if method == "setWebhook":
            return 200, {"ok": True, "result": True}
        if method == "deleteWebhook":
            self.webhook_url = ""
            return 200, {"ok": True, "result": True}
        if method == "getWebhookInfo":
            return 200, {
                "ok": True,
                "result": {
                    "url": self.webhook_url,
                    "has_custom_certificate": False,
                    "pending_update_count": 0,
                },
            }
        if method in {"sendChatAction", "answerCallbackQuery"}:
            return 200, {"ok": True, "result": True}
        if method == "getFile":
            file_id = str(payload.get("file_id", ""))
            file = self.reported_files.get(file_id)
            if file is None:
                return 200, {
                    "ok": False,
                    "error_code": 400,
                    "description": "Bad Request: invalid file_id",
                }
            return 200, {"ok": True, "result": file}
        return 404, {"ok": False, "error_code": 404, "description": "Not Found"}


@given("a Telegram bot API fake")
def step_fake_bot_api(context):
    fake = _FakeTelegramAPI()
    context.add_cleanup(fake.stop)
    _store(context, "telegram_fake", fake)


@given("a Telegram bot adapter")
def step_bot_adapter(context):
    fake = _fake(context)
    config = TelegramConfig(
        BOT_TOKEN=SecretStr("123456:TEST-TOKEN"),
        BASE_URL=fake.base_url,
        TIMEOUT=5.0,
        LONG_POLL_TIMEOUT=0,
    )
    _install_adapter(context, config)


@given("a Telegram bot adapter pointing at an unreachable Bot API")
def step_unreachable_adapter(context):
    config = TelegramConfig(
        BOT_TOKEN=SecretStr("123456:TEST-TOKEN"),
        BASE_URL="http://127.0.0.1:1",
        TIMEOUT=1.0,
    )
    _install_adapter(context, config)


def _install_adapter(context, config):
    adapter = TelegramBotAdapter(config)
    scenario_context = get_current_scenario_context(context)
    scenario_context.async_adapter = adapter
    scenario_context.store("telegram_adapter", adapter)


@given('the Telegram API will fail "{method}" with status {status:d} and retry_after {retry_after:d}')
def step_fail_with_retry(context, method, status, retry_after):
    _fake(context).errors[method] = (
        status,
        {
            "ok": False,
            "error_code": status,
            "description": "Too Many Requests: retry later",
            "parameters": {"retry_after": retry_after},
        },
    )


@given('the Telegram API will fail "{method}" with status {status:d}')
def step_fail(context, method, status):
    _fake(context).errors[method] = (
        status,
        {"ok": False, "error_code": status, "description": "Unauthorized"},
    )


@given('the Telegram API reports file "{file_id}" with size {size:d}')
def step_report_file(context, file_id, size):
    _fake(context).reported_files[file_id] = {
        "file_id": file_id,
        "file_unique_id": file_id,
        "file_size": size,
        "file_path": f"documents/{file_id}.bin",
    }


@given('a temporary Telegram document "{name}" with content "{content}"')
def step_temporary_document(context, name, content):
    directory = TemporaryDirectory()
    context.add_cleanup(directory.cleanup)
    path = Path(directory.name) / name
    path.write_text(content, encoding="utf-8")
    _store(context, "telegram_document_path", path)


@when("I fetch the bot identity")
async def step_fetch_bot_identity(context):
    _store(context, "telegram_user", await _adapter(context).get_me())


@when('I send "{text}" to chat {chat_id:d} with parse mode "{parse_mode}"')
async def step_send_with_parse_mode(context, text, chat_id, parse_mode):
    message = await _adapter(context).send_message(
        chat_id,
        text,
        parse_mode=TelegramParseMode(parse_mode),
    )
    _store(context, "telegram_message", message)


@when('I send "{text}" to chat {chat_id:d}')
async def step_send(context, text, chat_id):
    _store(context, "telegram_message", await _adapter(context).send_message(chat_id, text))


@when('I edit message {message_id:d} in chat {chat_id:d} to "{text}"')
async def step_edit(context, message_id, chat_id, text):
    message = await _adapter(context).edit_message_text(chat_id, message_id, text)
    _store(context, "telegram_message", message)


@when("I delete message {message_id:d} in chat {chat_id:d}")
async def step_delete(context, message_id, chat_id):
    _store(context, "telegram_deleted", await _adapter(context).delete_message(chat_id, message_id))


@when('I send the Telegram document "{name}" to chat {chat_id:d} with caption "{caption}"')
async def step_send_document(context, name, chat_id, caption):
    path = _get(context, "telegram_document_path")
    if path is None or path.name != name:
        raise AssertionError(f"No temporary Telegram document named {name}")
    message = await _adapter(context).send_document(chat_id, path, caption=caption)
    _store(context, "telegram_message", message)


@when("I forward message {message_id:d} from chat {from_chat_id:d} to chat {chat_id:d}")
async def step_forward(context, message_id, from_chat_id, chat_id):
    message = await _adapter(context).forward_message(chat_id, from_chat_id, message_id)
    _store(context, "telegram_message", message)


@when('I call the Telegram method "{method}" with "chat_id" {chat_id:d}')
async def step_call_method(context, method, chat_id):
    result = await _adapter(context).call_method(method, {"chat_id": chat_id})
    _store(context, "telegram_raw_result", result)


@when("I request Telegram updates with offset {offset:d} and timeout {timeout:d}")
async def step_get_updates(context, offset, timeout):
    updates = await _adapter(context).get_updates(offset=offset, timeout=timeout)
    _store(context, "telegram_updates", updates)


@when('I set the Telegram webhook to "{url}" with secret "{secret}"')
async def step_set_webhook(context, url, secret):
    _store(context, "telegram_webhook_set", await _adapter(context).set_webhook(url, secret_token=secret))
    _store(context, "telegram_webhook_info", await _adapter(context).get_webhook_info())


@when('I answer Telegram callback query "{callback_id}" with text "{text}"')
async def step_answer_callback(context, callback_id, text):
    _store(context, "telegram_callback_answered", await _adapter(context).answer_callback_query(callback_id, text=text))


@when('I download Telegram file "{file_id}"')
async def step_download(context, file_id):
    _store(context, "telegram_download", await _adapter(context).download_file(file_id))


@when('I try to download Telegram file "{file_id}" with a maximum of {max_bytes:d} bytes')
async def step_download_with_limit(context, file_id, max_bytes):
    await _capture_error(context, _adapter(context).download_file(file_id, max_bytes=max_bytes))


@when('I try to send "{text}" to chat {chat_id:d}')
async def step_try_send(context, text, chat_id):
    await _capture_error(context, _adapter(context).send_message(chat_id, text))


@when("I try to fetch the bot identity")
async def step_try_fetch(context):
    await _capture_error(context, _adapter(context).get_me())


async def _capture_error(context, awaitable):
    try:
        await awaitable
    except BaseError as error:
        _store(context, "telegram_error", error)
    else:
        raise AssertionError("Expected a Telegram adapter error")


@when("I build a Telegram adapter without a bot token")
def step_adapter_without_token(context):
    try:
        TelegramBotAdapter(TelegramConfig())
    except ConfigurationError as error:
        _store(context, "telegram_error", error)
    else:
        raise AssertionError("Expected a configuration error")


@when("I build a Telegram config with {field} set to {value}")
def step_invalid_config(context, field, value):
    try:
        TelegramConfig(**{field: int(value)})
    except ValidationError as error:
        _store(context, "telegram_validation_error", error)
    else:
        raise AssertionError(f"Expected the Telegram config to reject {field}")


@then('the bot username is "{username}"')
def step_bot_username(context, username):
    assert _get(context, "telegram_user").username == username


@then("the bot id is {user_id:d}")
def step_bot_id(context, user_id):
    assert _get(context, "telegram_user").id == user_id


@then('the message text is "{text}"')
def step_message_text(context, text):
    assert _get(context, "telegram_message").text == text


@then('the message caption is "{caption}"')
def step_message_caption(context, caption):
    assert _get(context, "telegram_message").caption == caption


@then("the message was sent to chat {chat_id:d}")
def step_message_chat(context, chat_id):
    assert _last_request(context, "sendMessage")["payload"]["chat_id"] == chat_id


@then("the raw Telegram result has chat id {chat_id:d}")
def step_raw_result_chat(context, chat_id):
    assert _get(context, "telegram_raw_result")["id"] == chat_id


@then("the delete request succeeded")
def step_delete_succeeded(context):
    assert _get(context, "telegram_deleted") is True


@then('the Telegram API received a "{method}" request with "{key}" "{value}"')
def step_request_field(context, method, key, value):
    assert _last_request(context, method)["payload"][key] == value


@then('the Telegram API received a "{method}" request for message {message_id:d} in chat {chat_id:d}')
def step_request_message(context, method, message_id, chat_id):
    payload = _last_request(context, method)["payload"]
    assert payload["message_id"] == message_id
    assert payload["chat_id"] == chat_id


@then('the Telegram API received an uploaded "{field}" named "{name}" with content "{content}"')
def step_request_upload(context, field, name, content):
    filename, data, _ = _last_request(context, "sendDocument")["files"][field]
    assert filename == name
    assert data.decode("utf-8") == content


@then("{count:d} Telegram updates are returned")
def step_update_count(context, count):
    assert len(_get(context, "telegram_updates")) == count


@then('Telegram update {update_id:d} has a message with text "{text}"')
def step_update_message(context, update_id, text):
    updates = [update for update in _get(context, "telegram_updates") if update.update_id == update_id]
    assert len(updates) == 1
    assert updates[0].message is not None
    assert updates[0].message.text == text


@then('Telegram update {update_id:d} has a callback query with data "{data}"')
def step_update_callback(context, update_id, data):
    updates = [update for update in _get(context, "telegram_updates") if update.update_id == update_id]
    assert len(updates) == 1
    assert updates[0].callback_query is not None
    assert updates[0].callback_query.data == data


@then("the Telegram webhook was set")
def step_webhook_set(context):
    assert _get(context, "telegram_webhook_set") is True


@then('the Telegram webhook info URL is "{url}"')
def step_webhook_url(context, url):
    assert _get(context, "telegram_webhook_info").url == url


@then("the callback answer succeeded")
def step_callback_succeeded(context):
    assert _get(context, "telegram_callback_answered") is True


@then('the downloaded bytes are "{content}"')
def step_downloaded_bytes(context, content):
    assert _get(context, "telegram_download").decode("utf-8") == content


@then("a rate limit error is raised with retry_after {retry_after:d}")
def step_rate_limit(context, retry_after):
    error = _get(context, "telegram_error")
    assert isinstance(error, RateLimitExceededError)
    assert error.additional_data["retry_after"] == retry_after


@then("an invalid token error is raised")
def step_invalid_token(context):
    assert isinstance(_get(context, "telegram_error"), InvalidTokenError)


@then('a Telegram configuration error is raised for "{operation}"')
def step_configuration_error(context, operation):
    error = _get(context, "telegram_error")
    assert isinstance(error, ConfigurationError)
    assert error.additional_data["operation"] == operation


@then('a network error is raised for "{service}"')
def step_network_error(context, service):
    error = _get(context, "telegram_error")
    assert isinstance(error, NetworkError)
    assert error.additional_data["service"] == service


@then("a file too large error is raised for {file_size:d} bytes")
def step_file_too_large(context, file_size):
    error = _get(context, "telegram_error")
    assert isinstance(error, FileTooLargeError)
    assert error.additional_data["file_size"] == file_size


@then("the Telegram config is rejected for {field}")
def step_config_rejected(context, field):
    error = _get(context, "telegram_validation_error")
    assert field in {str(item["loc"][0]) for item in error.errors()}
