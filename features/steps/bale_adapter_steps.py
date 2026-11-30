import inspect
import json
import logging

import httpx2
from behave import given, then, when
from pydantic import ValidationError

from archipy.adapters.bale import AsyncBaleBotAdapter, BaleBotAdapter
from archipy.configs.config_template import BaleConfig
from archipy.models.dtos.bale_dtos import (
    BaleAnswerCallbackQueryRequestDTO,
    BaleBotCommandDTO,
    BaleEditMessageTextRequestDTO,
    BaleForwardMessageRequestDTO,
    BaleInlineKeyboardButtonDTO,
    BaleInlineKeyboardMarkupDTO,
    BaleInputFileDTO,
    BaleSendMediaRequestDTO,
    BaleSendMessageRequestDTO,
    BaleSetWebhookRequestDTO,
)
from archipy.models.types.bale_types import BaleChatAction
from archipy.models.errors import (
    BadGatewayError,
    ConfigurationError,
    InvalidTokenError,
    NetworkError,
    RateLimitExceededError,
    ServiceUnavailableError,
)
from features.test_helpers import get_current_scenario_context

logger = logging.getLogger(__name__)

ERROR_TYPES = {
    "BadGatewayError": BadGatewayError,
    "ConfigurationError": ConfigurationError,
    "InvalidTokenError": InvalidTokenError,
    "NetworkError": NetworkError,
    "RateLimitExceededError": RateLimitExceededError,
    "ServiceUnavailableError": ServiceUnavailableError,
}

MESSAGE_DATE = 1700000000


def _state(context):
    scenario_context = get_current_scenario_context(context)
    state = scenario_context.get("bale_state")
    if state is None:
        state = {
            "responses": {},
            "requests": [],
            "download_content": b"file-bytes",
            "unreachable": False,
            "error": None,
            "result": None,
        }
        scenario_context.store("bale_state", state)
    return state


def _handler(state):
    def handle(request):
        state["requests"].append(
            {
                "method": request.method,
                "path": request.url.path,
                "content_type": request.headers.get("content-type", ""),
                "body": request.content,
            },
        )
        if state["unreachable"]:
            raise httpx2.ConnectError("Bale is unreachable")
        if request.method == "GET":
            return httpx2.Response(200, content=state["download_content"])
        method = request.url.path.rsplit("/", 1)[-1]
        response = state["responses"].get(method)
        if response is None:
            return httpx2.Response(
                200,
                json={"ok": False, "error_code": 404, "description": f"unscripted {method}"},
            )
        status, payload = response
        return httpx2.Response(status, json=payload)

    return handle


def _adapter(context):
    return get_current_scenario_context(context).get("bale_adapter")


def _message(message_id, text):
    return {
        "message_id": message_id,
        "date": MESSAGE_DATE,
        "chat": {"id": 7, "type": "private"},
        "from": {"id": 1, "is_bot": True, "first_name": "Bot"},
        "text": text,
    }


def _last_request(context):
    requests = _state(context)["requests"]
    assert requests, "The Bale API received no request"
    return requests[-1]


def _last_json(context):
    request = _last_request(context)
    return json.loads(request["body"])


async def _invoke(context, call):
    state = _state(context)
    state["error"] = None
    state["result"] = None
    try:
        result = call()
        if inspect.isawaitable(result):
            result = await result
        state["result"] = result
    except Exception as exception:
        state["error"] = exception


@given("a {kind:w} Bale adapter with a fake token")
def step_given_adapter(context, kind):
    state = _state(context)
    adapter_class = AsyncBaleBotAdapter if kind == "async" else BaleBotAdapter
    adapter = adapter_class(
        BaleConfig(TOKEN="123:fake"),
        transport=httpx2.MockTransport(_handler(state)),
    )
    get_current_scenario_context(context).store("bale_adapter", adapter)


@given("a Bale adapter without a token")
def step_given_adapter_without_token(context):
    state = _state(context)
    try:
        BaleBotAdapter(BaleConfig())
    except Exception as exception:
        state["error"] = exception


@given('the Bale API returns a bot named "{username}"')
def step_given_bot(context, username):
    _state(context)["responses"]["getMe"] = (
        200,
        {
            "ok": True,
            "result": {"id": 1, "is_bot": True, "first_name": "Test", "username": username},
        },
    )


@given("the Bale API acknowledges messages with id {message_id:d}")
def step_given_messages(context, message_id):
    _state(context)["responses"]["sendMessage"] = (
        200,
        {"ok": True, "result": _message(message_id, "سلام")},
    )


@given("the Bale API acknowledges documents with id {message_id:d}")
def step_given_documents(context, message_id):
    _state(context)["responses"]["sendDocument"] = (
        200,
        {"ok": True, "result": _message(message_id, "")},
    )


@given("the Bale API acknowledges edits with message id {message_id:d}")
def step_given_edits(context, message_id):
    _state(context)["responses"]["editMessageText"] = (
        200,
        {"ok": True, "result": _message(message_id, "سلام دوباره")},
    )


@given('the Bale API returns chat {chat_id:d} titled "{title}"')
def step_given_chat(context, chat_id, title):
    _state(context)["responses"]["getChat"] = (
        200,
        {"ok": True, "result": {"id": chat_id, "type": "group", "title": title}},
    )


@given('the Bale API answers "{method}" with JSON:')
def step_given_json(context, method):
    _state(context)["responses"][method] = (200, {"ok": True, "result": json.loads(context.text)})


@given('the Bale API returns file "{file_path}" for "{file_id}"')
def step_given_file(context, file_path, file_id):
    _state(context)["responses"]["getFile"] = (
        200,
        {
            "ok": True,
            "result": {
                "file_id": file_id,
                "file_unique_id": f"unique-{file_id}",
                "file_size": 10,
                "file_path": file_path,
            },
        },
    )


@given("the Bale API accepts webhooks")
def step_given_webhooks(context):
    _state(context)["responses"]["setWebhook"] = (200, {"ok": True, "result": True})


@given("the Bale API accepts webhook deletion")
def step_given_webhook_deletion(context):
    _state(context)["responses"]["deleteWebhook"] = (200, {"ok": True, "result": True})


@given("the Bale API accepts callback answers")
def step_given_callback_answers(context):
    _state(context)["responses"]["answerCallbackQuery"] = (200, {"ok": True, "result": True})


@given("the Bale API accepts chat actions")
def step_given_chat_actions(context):
    _state(context)["responses"]["sendChatAction"] = (200, {"ok": True, "result": True})


@given("the Bale API copies messages to id {message_id:d}")
def step_given_copies(context, message_id):
    _state(context)["responses"]["copyMessage"] = (
        200,
        {"ok": True, "result": {"message_id": message_id}},
    )


@given('the Bale API fails "{method}" with HTTP {status:d}')
def step_given_http_failure(context, method, status):
    _state(context)["responses"][method] = (
        status,
        {"ok": False, "error_code": status, "description": "Server Error"},
    )


@given("the Bale API accepts commands")
def step_given_commands(context):
    state = _state(context)
    state["responses"]["setMyCommands"] = (200, {"ok": True, "result": True})
    state["responses"]["getMyCommands"] = (
        200,
        {"ok": True, "result": [{"command": "start", "description": "شروع"}]},
    )


@given('the Bale API rejects "{method}" as unauthorized')
def step_given_unauthorized(context, method):
    _state(context)["responses"][method] = (
        200,
        {"ok": False, "error_code": 401, "description": "Unauthorized"},
    )


@given('the Bale API floods "{method}" for {seconds:d} seconds')
def step_given_flood(context, method, seconds):
    _state(context)["responses"][method] = (
        420,
        {
            "ok": False,
            "error_code": 420,
            "description": "Too Many Requests: retry later",
            "parameters": {"retry_after": seconds},
        },
    )


@given('the Bale API rate-limits "{method}" for {seconds:d} seconds')
def step_given_rate_limit(context, method, seconds):
    _state(context)["responses"][method] = (
        200,
        {
            "ok": False,
            "error_code": 429,
            "description": "Too Many Requests",
            "parameters": {"retry_after": seconds},
        },
    )


@given('I build a disabled Bale inline button "{text}"')
def step_given_disabled_button(context, text):
    get_current_scenario_context(context).store(
        "bale_disabled_button",
        BaleInlineKeyboardButtonDTO(text=text, disabled=True),
    )


@then("the Bale disabled button has no action")
def step_then_disabled_button(context):
    button = get_current_scenario_context(context).get("bale_disabled_button")
    payload = button.model_dump(mode="json", by_alias=True, exclude_none=True)
    assert payload["disabled"] == {}
    assert not any(payload.get(field) for field in ("url", "callback_data", "web_app", "copy_text"))


@given("the Bale API is unreachable")
def step_given_unreachable(context):
    _state(context)["unreachable"] = True


@given('I try to create a Bale config with base URL "{url}"')
def step_given_insecure_base_url(context, url):
    state = _state(context)
    try:
        BaleConfig(TOKEN="123:fake", BASE_URL=url)
    except Exception as exception:
        state["error"] = exception


@given('I try to create a Bale webhook request for "{url}"')
def step_given_insecure_webhook(context, url):
    state = _state(context)
    try:
        BaleSetWebhookRequestDTO(url=url)
    except Exception as exception:
        state["error"] = exception


@when("I request the Bale bot identity")
async def step_when_get_me(context):
    await _invoke(context, lambda: _adapter(context).get_me())


@when('I send "{text}" to Bale chat {chat_id:d}')
async def step_when_send_message(context, text, chat_id):
    request = BaleSendMessageRequestDTO(chat_id=chat_id, text=text)
    await _invoke(context, lambda: _adapter(context).send_message(request))


@when('I send "{text}" to Bale chat {chat_id:d} with an inline button "{label}" carrying "{data}"')
async def step_when_send_message_with_button(context, text, chat_id, label, data):
    markup = BaleInlineKeyboardMarkupDTO(
        inline_keyboard=[[BaleInlineKeyboardButtonDTO(text=label, callback_data=data)]],
    )
    request = BaleSendMessageRequestDTO(chat_id=chat_id, text=text, reply_markup=markup)
    await _invoke(context, lambda: _adapter(context).send_message(request))


@when('I send a Bale document named "{filename}" with content "{content}" to chat {chat_id:d}')
async def step_when_send_document(context, filename, content, chat_id):
    request = BaleSendMediaRequestDTO(
        chat_id=chat_id,
        media=BaleInputFileDTO(filename=filename, content=content.encode()),
    )
    await _invoke(context, lambda: _adapter(context).send_document(request))


@when("I poll Bale updates")
async def step_when_poll(context):
    await _invoke(context, lambda: _adapter(context).get_updates())


@when("I read Bale chat {chat_id:d}")
async def step_when_get_chat(context, chat_id):
    await _invoke(context, lambda: _adapter(context).get_chat(chat_id))


@when('I download Bale file "{file_id}"')
async def step_when_download(context, file_id):
    await _invoke(context, lambda: _adapter(context).download_file(file_id))


@when('I set the Bale webhook to "{url}"')
async def step_when_set_webhook(context, url):
    request = BaleSetWebhookRequestDTO(url=url)
    await _invoke(context, lambda: _adapter(context).set_webhook(request))


@when('I set a Bale command "{command}" described as "{description}"')
async def step_when_set_command(context, command, description):
    commands = [BaleBotCommandDTO(command=command, description=description)]
    await _invoke(context, lambda: _adapter(context).set_my_commands(commands))


@when('I answer Bale callback "{callback_id}" with "{text}"')
async def step_when_answer_callback(context, callback_id, text):
    request = BaleAnswerCallbackQueryRequestDTO(callback_query_id=callback_id, text=text)
    await _invoke(context, lambda: _adapter(context).answer_callback_query(request))


@when("I delete the Bale webhook")
async def step_when_delete_webhook(context):
    await _invoke(context, lambda: _adapter(context).delete_webhook())


@when("I copy Bale message {message_id:d} from chat {from_chat_id:d} to chat {chat_id:d}")
async def step_when_copy_message(context, message_id, from_chat_id, chat_id):
    request = BaleForwardMessageRequestDTO(
        chat_id=chat_id,
        from_chat_id=from_chat_id,
        message_id=message_id,
    )
    await _invoke(context, lambda: _adapter(context).copy_message(request))


@when("I show Bale typing in chat {chat_id:d}")
async def step_when_typing(context, chat_id):
    await _invoke(context, lambda: _adapter(context).send_chat_action(chat_id, BaleChatAction.TYPING))


@when("I read Bale commands")
async def step_when_get_commands(context):
    await _invoke(context, lambda: _adapter(context).get_my_commands())


@when('I edit Bale message {message_id:d} in chat {chat_id:d} to "{text}"')
async def step_when_edit_message(context, message_id, chat_id, text):
    request = BaleEditMessageTextRequestDTO(chat_id=chat_id, message_id=message_id, text=text)
    await _invoke(context, lambda: _adapter(context).edit_message_text(request))


@then('the Bale bot username is "{username}"')
def step_then_username(context, username):
    result = _state(context)["result"]
    assert result.username == username


@then('the Bale API received a POST to "{method}"')
def step_then_received(context, method):
    request = _last_request(context)
    assert request["method"] == "POST"
    assert request["path"].endswith(f"/{method}")


@then('the Bale chat title is "{title}"')
def step_then_chat_title(context, title):
    assert _state(context)["result"].title == title


@then("the Bale message id is {message_id:d}")
def step_then_message_id(context, message_id):
    assert _state(context)["result"].message_id == message_id


@then('the Bale message text is "{text}"')
def step_then_message_text(context, text):
    assert _state(context)["result"].text == text


@then("the Bale request body has chat id {chat_id:d} and text \"{text}\"")
def step_then_body_text(context, chat_id, text):
    body = _last_json(context)
    assert body["chat_id"] == chat_id
    assert body["text"] == text


@then('the Bale request body has an inline button "{label}" carrying "{data}"')
def step_then_inline_button(context, label, data):
    button = _last_json(context)["reply_markup"]["inline_keyboard"][0][0]
    assert button["text"] == label
    assert button["callback_data"] == data


@then('the Bale request body has message {message_id:d} and text "{text}"')
def step_then_edit_body(context, message_id, text):
    body = _last_json(context)
    assert body["message_id"] == message_id
    assert body["text"] == text


@then('the Bale upload contains filename "{filename}" and content "{content}"')
def step_then_upload(context, filename, content):
    request = _last_request(context)
    assert request["content_type"].startswith("multipart/form-data")
    body = request["body"]
    assert f'filename="{filename}"'.encode() in body
    assert content.encode() in body


@then("Bale update {index:d} has text \"{text}\" from user {user_id:d}")
def step_then_update_text(context, index, text, user_id):
    update = _state(context)["result"][index]
    assert update.message.text == text
    assert update.message.from_user.id == user_id


@then("Bale update {index:d} has callback data \"{data}\" from user {user_id:d}")
def step_then_update_callback(context, index, data, user_id):
    update = _state(context)["result"][index]
    assert update.callback_query.data == data
    assert update.callback_query.from_user.id == user_id


@then('the downloaded Bale content is "{content}"')
def step_then_downloaded(context, content):
    assert _state(context)["result"].decode() == content


@then("the Bale call succeeds")
def step_then_succeeds(context):
    state = _state(context)
    assert state["error"] is None
    assert state["result"] is True


@then('the Bale request body has url "{url}"')
def step_then_webhook_url(context, url):
    assert _last_json(context)["url"] == url


@then("the Bale webhook request is rejected")
def step_then_webhook_rejected(context):
    assert isinstance(_state(context)["error"], ValidationError)


@then("the Bale config is rejected")
def step_then_config_rejected(context):
    assert isinstance(_state(context)["error"], ValidationError)


@then('the Bale call fails with "{error_name}"')
def step_then_fails(context, error_name):
    error = _state(context)["error"]
    expected = ERROR_TYPES[error_name]
    assert isinstance(error, expected), f"expected {expected.__name__}, got {type(error).__name__}: {error}"


@then("the Bale error carries retry after {seconds:d}")
def step_then_retry_after(context, seconds):
    assert _state(context)["error"].additional_data["retry_after"] == seconds


@then('the Bale request body has command "{command}" described as "{description}"')
def step_then_command(context, command, description):
    entry = _last_json(context)["commands"][0]
    assert entry["command"] == command
    assert entry["description"] == description


@then('Bale command {index:d} is "{command}"')
def step_then_read_command(context, index, command):
    assert _state(context)["result"][index].command == command


@then('the Bale request body has callback "{callback_id}" and text "{text}"')
def step_then_callback_body(context, callback_id, text):
    body = _last_json(context)
    assert body["callback_query_id"] == callback_id
    assert body["text"] == text


@then("the Bale copied message id is {message_id:d}")
def step_then_copied_id(context, message_id):
    assert _state(context)["result"].message_id == message_id


@then("the Bale request body has from chat {from_chat_id:d} and message {message_id:d}")
def step_then_copy_body(context, from_chat_id, message_id):
    body = _last_json(context)
    assert body["from_chat_id"] == from_chat_id
    assert body["message_id"] == message_id


@then('the Bale request body has action "{action}"')
def step_then_action(context, action):
    assert _last_json(context)["action"] == action
