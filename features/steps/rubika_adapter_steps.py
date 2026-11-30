import inspect
import json
import logging
from unittest.mock import patch

import httpx2
from behave import given, then, when
from pydantic import SecretStr

from archipy.adapters.messaging.rubika import adapters as rubika_adapters
from archipy.adapters.messaging.rubika.webhooks import parse_inline_message, parse_update
from archipy.configs.base_config import BaseConfig
from archipy.configs.config_template import RubikaBotConfig
from archipy.models.dtos.rubika import (
    ForwardMessageRequestDTO,
    GetUpdatesRequestDTO,
    RubikaBotCommand,
    RubikaButton,
    RubikaKeypad,
    RubikaKeypadRow,
    RubikaMetadata,
    RubikaMetadataPart,
    SendContactRequestDTO,
    SendFileRequestDTO,
    SendLocationRequestDTO,
    SendMessageRequestDTO,
    SendPollRequestDTO,
    SetCommandsRequestDTO,
    UpdateBotEndpointsRequestDTO,
)
from archipy.models.types.rubika_types import (
    RubikaButtonType,
    RubikaChatKeypadType,
    RubikaEndpointType,
    RubikaFileType,
    RubikaMetadataType,
)
from features.test_helpers import get_current_scenario_context

BASE_URL = "https://botapi.test/v3"
KINDS = {
    "sync": (False, rubika_adapters.RubikaBotAdapter),
    "async": (True, rubika_adapters.AsyncRubikaBotAdapter),
}


class _StubHttpClient:
    """Recording stand-in for httpx2.Client / httpx2.AsyncClient (the third-party boundary)."""

    def __init__(self, state, is_async, proxy=None, timeout=None, **kwargs):
        self.proxy = proxy
        self.timeout = timeout
        self.closed = False
        self._state = state
        state["clients"].append(self)
        self.post = self._post_async if is_async else self._post

    def _post(self, url, json=None, files=None, **kwargs):
        method = "upload" if files is not None else str(url).rstrip("/").rsplit("/", 1)[-1]
        self._state["calls"].append({"method": method, "url": str(url), "json": json, "files": files})
        outcome = self._state["script"].get(method)
        if outcome is None:
            raise AssertionError(f"Unscripted Rubika endpoint {method}")
        if outcome["kind"] == "raise":
            raise outcome["exception"]
        request = httpx2.Request("POST", str(url))
        if outcome["json"] is not None:
            return httpx2.Response(outcome["status"], json=outcome["json"], request=request)
        return httpx2.Response(outcome["status"], content=outcome["raw"], request=request)

    async def _post_async(self, url, json=None, files=None, **kwargs):
        return self._post(url, json=json, files=files, **kwargs)

    def close(self):
        self.closed = True

    async def aclose(self):
        self.closed = True


def _state(context):
    """Return per-scenario fake-API state, installing the client patches on first use."""
    scenario_context = get_current_scenario_context(context)
    state = scenario_context.get("rubika_state")
    if state is not None:
        return state
    state = {"script": {}, "calls": [], "clients": []}

    def sync_factory(**kwargs):
        return _StubHttpClient(state, False, **kwargs)

    def async_factory(**kwargs):
        return _StubHttpClient(state, True, **kwargs)

    sync_patch = patch.object(httpx2, "Client", sync_factory)
    async_patch = patch.object(httpx2, "AsyncClient", async_factory)
    sync_patch.start()
    async_patch.start()
    context.add_cleanup(sync_patch.stop)
    context.add_cleanup(async_patch.stop)
    scenario_context.store("rubika_state", state)
    return state


def _make_config(token, base_url=BASE_URL, timeout=None, proxies=None):
    return RubikaBotConfig(
        TOKEN=SecretStr(token) if token is not None else None,
        BASE_URL=base_url,
        TIMEOUT=timeout or 30,
        PROXIES=proxies,
    )


def _try_create(context, kind, config):
    _state(context)
    scenario_context = get_current_scenario_context(context)
    scenario_context.store("error", None)
    adapter_class = KINDS[kind][1]
    try:
        scenario_context.store("adapter", adapter_class(config))
    except Exception as exception:
        scenario_context.store("error", exception)


async def _call(context, method_name, *args):
    scenario_context = get_current_scenario_context(context)
    scenario_context.store("error", None)
    scenario_context.store("result", None)
    try:
        result = getattr(scenario_context.get("adapter"), method_name)(*args)
        if inspect.isawaitable(result):
            result = await result
        scenario_context.store("result", result)
    except Exception as exception:
        scenario_context.store("error", exception)


def _parse(context, parser, body):
    scenario_context = get_current_scenario_context(context)
    scenario_context.store("error", None)
    scenario_context.store("result", None)
    try:
        scenario_context.store("result", parser(json.loads(body)))
    except Exception as exception:
        scenario_context.store("error", exception)


def _result(context):
    scenario_context = get_current_scenario_context(context)
    assert scenario_context.get("error") is None, f"Unexpected error: {scenario_context.get('error')!r}"
    return scenario_context.get("result")


def _convert(value):
    lowered = value.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    if lowered == "null":
        return None
    try:
        return int(value)
    except ValueError:
        return value


def _dig(data, path):
    current = data
    for part in path.split("."):
        if isinstance(current, list):
            current = current[int(part)]
        elif isinstance(current, dict):
            current = current[part]
        else:
            raise KeyError(path)
    return current


def _last_call(context):
    calls = _state(context)["calls"]
    assert calls, "No Rubika request was made"
    return calls[-1]


@given("a {kind} Rubika adapter")
def step_given_adapter(context, kind):
    _try_create(context, kind, _make_config("test-token"))


@given('a {kind} Rubika adapter with token "{token}" and base URL "{url}"')
def step_given_adapter_with_url(context, kind, token, url):
    _try_create(context, kind, _make_config(token, url))


@given('a {kind} Rubika adapter with a {timeout:d} second timeout and proxy "{proxy}"')
def step_given_adapter_with_timeout_and_proxy(context, kind, timeout, proxy):
    _try_create(context, kind, _make_config("test-token", timeout=timeout, proxies={"socks5": proxy}))


@given("Rubika debug logging is captured")
def step_given_log_capture(context):
    records = []

    class _Collector(logging.Handler):
        def emit(self, record):
            records.append(record.getMessage())

    handler = _Collector(level=logging.DEBUG)
    adapter_logger = logging.getLogger(rubika_adapters.__name__)
    original_level = adapter_logger.level
    adapter_logger.setLevel(logging.DEBUG)
    adapter_logger.addHandler(handler)
    context.add_cleanup(adapter_logger.removeHandler, handler)
    context.add_cleanup(adapter_logger.setLevel, original_level)
    get_current_scenario_context(context).store("rubika_logs", records)


@given('the Rubika "{endpoint}" endpoint answers {status:d} with JSON:')
def step_given_answers_json(context, endpoint, status):
    _state(context)["script"][endpoint] = {
        "kind": "response",
        "status": status,
        "json": json.loads(context.text),
        "raw": None,
    }


@given('the Rubika "{endpoint}" endpoint answers {status:d} with raw body "{body}"')
def step_given_answers_raw(context, endpoint, status, body):
    _state(context)["script"][endpoint] = {
        "kind": "response",
        "status": status,
        "json": None,
        "raw": body.encode(),
    }


@given('the Rubika "{endpoint}" endpoint fails with a {failure}')
def step_given_failure(context, endpoint, failure):
    exception = httpx2.ReadTimeout("timed out") if failure == "timeout" else httpx2.ConnectError("refused")
    _state(context)["script"][endpoint] = {"kind": "raise", "exception": exception}


@given('the global Rubika token is "{token}"')
def step_given_global_token(context, token):
    rubika_config = BaseConfig.global_config().RUBIKA_BOT
    original = rubika_config.TOKEN
    rubika_config.TOKEN = SecretStr(token)
    context.add_cleanup(setattr, rubika_config, "TOKEN", original)


@when("I create a {kind} Rubika adapter without a token")
def step_when_create_without_token(context, kind):
    _try_create(context, kind, _make_config(None))


@when("I create a {kind} Rubika adapter from global config")
def step_when_create_from_global_config(context, kind):
    _state(context)
    scenario_context = get_current_scenario_context(context)
    scenario_context.store("error", None)
    adapter_class = KINDS[kind][1]
    try:
        scenario_context.store("adapter", adapter_class())
    except Exception as exception:
        scenario_context.store("error", exception)


@when("I read the Rubika bot profile")
async def step_when_get_me(context):
    await _call(context, "get_me")


@when('I send Rubika message "{text}" to chat "{chat}"')
async def step_when_send_message(context, text, chat):
    await _call(context, "send_message", SendMessageRequestDTO(chat_id=chat, text=text))


@when('I send a Rubika keypad message to chat "{chat}"')
async def step_when_send_keypad_message(context, chat):
    keypad = RubikaKeypad(
        rows=[RubikaKeypadRow(buttons=[RubikaButton(id="100", type=RubikaButtonType.SIMPLE, button_text="OK")])],
    )
    metadata = RubikaMetadata(
        meta_data_parts=[RubikaMetadataPart(type=RubikaMetadataType.BOLD, from_index=0, length=4)],
    )
    await _call(
        context,
        "send_message",
        SendMessageRequestDTO(chat_id=chat, text="ping", inline_keypad=keypad, metadata=metadata),
    )


@when('I fetch Rubika updates after offset "{offset}"')
async def step_when_get_updates(context, offset):
    await _call(context, "get_updates", GetUpdatesRequestDTO(offset_id=offset, limit=10))


@when("I exercise every Rubika operation")
async def step_when_exercise_every_operation(context):
    adapter = get_current_scenario_context(context).get("adapter")
    assert adapter is not None
    responses = {
        "getChat": {"chat": {"chat_id": "u1"}},
        "sendPoll": {"message_id": "m1"},
        "sendLocation": {"message_id": "m1"},
        "sendContact": {"message_id": "m1"},
        "forwardMessage": {"new_message_id": "m2"},
        "editMessageText": {},
        "editMessageKeypad": {},
        "deleteMessage": {},
        "setCommands": {},
        "updateBotEndpoints": {"status": "Done"},
        "getFile": {"download_url": "https://file.test/report"},
        "sendFile": {"message_id": "m1"},
        "banChatMember": {},
        "unbanChatMember": {},
    }
    script = _state(context)["script"]
    for method, data in responses.items():
        script[method] = {"kind": "response", "status": 200, "json": {"status": "OK", "data": data}, "raw": None}
    keypad = RubikaKeypad(
        rows=[RubikaKeypadRow(buttons=[RubikaButton(id="1", type=RubikaButtonType.SIMPLE, button_text="OK")])],
    )
    operations = [
        lambda: adapter.get_chat("u1"),
        lambda: adapter.send_poll(SendPollRequestDTO(chat_id="u1", question="Q?", options=["a", "b"])),
        lambda: adapter.send_location(SendLocationRequestDTO(chat_id="u1", latitude="35.7", longitude="51.4")),
        lambda: adapter.send_contact(
            SendContactRequestDTO(chat_id="u1", first_name="A", last_name="B", phone_number="0900"),
        ),
        lambda: adapter.forward_message(
            ForwardMessageRequestDTO(from_chat_id="u1", message_id="m1", to_chat_id="u2"),
        ),
        lambda: adapter.edit_message_text("u1", "m1", "edited"),
        lambda: adapter.edit_message_keypad("u1", "m1", keypad),
        lambda: adapter.delete_message("u1", "m1"),
        lambda: adapter.set_commands(
            SetCommandsRequestDTO(bot_commands=[RubikaBotCommand(command="start", description="Start")]),
        ),
        lambda: adapter.update_bot_endpoints(
            UpdateBotEndpointsRequestDTO(url="https://bot.example.com/hook", type=RubikaEndpointType.RECEIVE_UPDATE),
        ),
        lambda: adapter.get_file("f1"),
        lambda: adapter.send_file(SendFileRequestDTO(chat_id="u1", file_id="f1")),
        lambda: adapter.ban_chat_member("g1", "u1"),
        lambda: adapter.unban_chat_member("g1", "u1"),
    ]
    scenario_context = get_current_scenario_context(context)
    scenario_context.store("error", None)
    try:
        for operation in operations:
            result = operation()
            if inspect.isawaitable(result):
                await result
    except Exception as exception:
        scenario_context.store("error", exception)


@then("the Rubika calls targeted these methods:")
def step_then_call_sequence(context):
    assert get_current_scenario_context(context).get("error") is None
    expected = [row[0].strip() for row in context.table]
    actual = [call["method"] for call in _state(context)["calls"]]
    assert actual == expected, f"expected {expected}, got {actual}"


@when('I upload Rubika file "{filename}" with content "{content}" as type "{file_type}"')
async def step_when_upload_file(context, filename, content, file_type):
    adapter = get_current_scenario_context(context).get("adapter")
    assert adapter is not None
    try:
        upload = adapter.request_send_file(RubikaFileType(file_type))
        if inspect.isawaitable(upload):
            upload = await upload
        result = adapter.upload_file(upload.upload_url, filename, content.encode())
        if inspect.isawaitable(result):
            result = await result
        get_current_scenario_context(context).store("result", result)
    except Exception as exception:
        get_current_scenario_context(context).store("error", exception)


@when('I set a new Rubika chat keypad without a keypad on chat "{chat}"')
async def step_when_set_keypad_without_payload(context, chat):
    await _call(context, "edit_chat_keypad", chat, RubikaChatKeypadType.NEW)


@when('I remove the Rubika chat keypad on chat "{chat}"')
async def step_when_remove_keypad(context, chat):
    await _call(context, "edit_chat_keypad", chat, RubikaChatKeypadType.REMOVE)


@when("I parse a Rubika update webhook body:")
def step_when_parse_update(context):
    _parse(context, parse_update, context.text)


@when("I parse a Rubika inline-message webhook body:")
def step_when_parse_inline(context):
    _parse(context, parse_inline_message, context.text)


@when("I close the Rubika adapter")
async def step_when_close(context):
    adapter = get_current_scenario_context(context).get("adapter")
    result = adapter.aclose() if hasattr(adapter, "aclose") else adapter.close()
    if inspect.isawaitable(result):
        await result


@then('the Rubika bot id is "{bot_id}" and username is "{username}"')
def step_then_bot_profile(context, bot_id, username):
    bot = _result(context)
    assert bot.bot_id == bot_id
    assert bot.username == username


@then('the Rubika bot avatar is "{file_id}"')
def step_then_bot_avatar(context, file_id):
    bot = _result(context)
    assert bot.avatar is not None
    assert bot.avatar.file_id == file_id


@then('the Rubika result message id is "{message_id}"')
def step_then_message_id(context, message_id):
    assert _result(context).message_id == message_id


@then('the Rubika result file id is "{file_id}"')
def step_then_file_id(context, file_id):
    assert _result(context).file_id == file_id


@then('the last Rubika request was to method "{method}"')
def step_then_request_method(context, method):
    assert _last_call(context)["method"] == method


@then('the first Rubika request was to method "{method}"')
def step_then_first_request_method(context, method):
    calls = _state(context)["calls"]
    assert calls
    assert calls[0]["method"] == method


@then('the first Rubika request JSON field "{path}" is "{value}"')
def step_then_first_json_field(context, path, value):
    calls = _state(context)["calls"]
    assert calls
    actual = _dig(calls[0]["json"], path)
    assert actual == _convert(value), f"{path}: expected {_convert(value)!r}, got {actual!r}"


@then('the last Rubika request URL is "{url}"')
def step_then_request_url(context, url):
    assert _last_call(context)["url"] == url


@then('the last Rubika request JSON field "{path}" is "{value}"')
def step_then_json_field(context, path, value):
    actual = _dig(_last_call(context)["json"], path)
    assert actual == _convert(value), f"{path}: expected {_convert(value)!r}, got {actual!r}"


@then('the last Rubika request has no field "{path}"')
def step_then_no_field(context, path):
    try:
        actual = _dig(_last_call(context)["json"], path)
    except (KeyError, IndexError, TypeError):
        return
    assert actual is None, f"{path} unexpectedly present with {actual!r}"


@then('the Rubika update batch has {count:d} updates and next offset "{offset}"')
def step_then_updates(context, count, offset):
    result = _result(context)
    assert len(result.updates) == count
    assert result.next_offset_id == offset


@then('the first Rubika update has type "{update_type}" and text "{text}"')
def step_then_first_update(context, update_type, text):
    update = _result(context).updates[0]
    assert update.type == update_type
    assert update.new_message is not None
    assert update.new_message.text == text


@then("the first Rubika update has timestamp {timestamp:d}")
def step_then_first_update_time(context, timestamp):
    update = _result(context).updates[0]
    assert update.new_message is not None
    assert update.new_message.time == timestamp


@then('the Rubika call fails with "{error}"')
def step_then_call_fails(context, error):
    exception = get_current_scenario_context(context).get("error")
    assert exception is not None, "Expected a Rubika failure, but the call succeeded"
    assert type(exception).__name__ == error, f"Expected {error}, got {type(exception).__name__}: {exception}"


@then('the Rubika failure carries status code {status_code:d}')
def step_then_status_code(context, status_code):
    exception = get_current_scenario_context(context).get("error")
    assert exception.additional_data.get("status_code") == status_code


@then('the Rubika failure carries error code "{error_code}"')
def step_then_error_code(context, error_code):
    exception = get_current_scenario_context(context).get("error")
    assert exception.additional_data.get("error_code") == error_code


@then('the Rubika failure carries resource type "{resource_type}"')
def step_then_resource_type(context, resource_type):
    exception = get_current_scenario_context(context).get("error")
    assert exception.additional_data.get("resource_type") == resource_type


@then('the Rubika debug logs mention method "{method}" but not "{secret}"')
def step_then_logs(context, method, secret):
    records = get_current_scenario_context(context).get("rubika_logs")
    assert any(f"method={method}" in record for record in records)
    assert all(secret not in record for record in records)


@then('the Rubika upload sent filename "{filename}" with content "{content}"')
def step_then_upload(context, filename, content):
    files = _last_call(context)["files"]
    assert files is not None
    sent_name, sent_content, _ = files["file"]
    assert sent_name == filename
    assert sent_content == content.encode()


@then('the parsed Rubika update has type "{update_type}" and button "{button_id}"')
def step_then_parsed_update(context, update_type, button_id):
    update = _result(context)
    assert update.type == update_type
    assert update.new_message is not None
    assert update.new_message.aux_data is not None
    assert update.new_message.aux_data.button_id == button_id


@then('the parsed Rubika update start id is "{start_id}"')
def step_then_parsed_start_id(context, start_id):
    update = _result(context)
    assert update.new_message.aux_data.start_id == start_id


@then('the parsed Rubika inline message has button "{button_id}" in chat "{chat_id}"')
def step_then_parsed_inline(context, button_id, chat_id):
    inline = _result(context)
    assert inline.aux_data is not None
    assert inline.aux_data.button_id == button_id
    assert inline.chat_id == chat_id


@then('the Rubika HTTP client times out after {timeout:d} seconds and uses proxy "{proxy}"')
def step_then_client_settings(context, timeout, proxy):
    clients = _state(context)["clients"]
    assert clients
    assert clients[-1].timeout == timeout
    assert clients[-1].proxy == proxy


@then("the Rubika HTTP client is closed")
def step_then_client_closed(context):
    clients = _state(context)["clients"]
    assert clients
    assert clients[-1].closed
