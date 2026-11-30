---
title: Telegram Adapter Tutorial
description: Practical examples for using the ArchiPy Telegram Bot API adapter.
---

# Telegram Adapter Tutorial

The Telegram adapter wraps the [Telegram Bot API](https://core.telegram.org/bots/api) with typed responses, async
HTTP calls, and ArchiPy domain errors. It supports long polling and webhooks, text and media messages, callback
queries, and file downloads.

## Installation

```bash
uv add "archipy[telegram]"
```

## Configuration

Configure the adapter through the `TELEGRAM` section of the global config or pass a `TelegramConfig` instance
directly.

### Environment Variables

> **Warning:** Keep `TELEGRAM__TOKEN` out of source control. Load it from the environment or a secrets store.

```bash
TELEGRAM__TOKEN=123456789:AAH...
TELEGRAM__BASE_URL=https://api.telegram.org  # point it at a local Bot API server when self-hosted
TELEGRAM__TIMEOUT=30
TELEGRAM__LONG_POLL_TIMEOUT=30  # 0 disables long polling; 50 is the Bot API maximum
TELEGRAM__DOWNLOAD_TIMEOUT=60
TELEGRAM__MAX_DOWNLOAD_SIZE=20971520  # 20 MiB, the Bot API download limit
TELEGRAM__MAX_UPLOAD_SIZE=52428800  # 50 MiB, the Bot API upload limit
TELEGRAM__VERIFY_SSL=true
# TELEGRAM__CA_BUNDLE=/etc/ssl/certs/telegram-ca.pem  # verify a self-hosted Bot API server
TELEGRAM__MAX_CONNECTIONS=10
TELEGRAM__MAX_KEEPALIVE_CONNECTIONS=5
```

Set `TELEGRAM__PROXIES` to route Bot API requests through an HTTP or SOCKS proxy:

```bash
TELEGRAM__PROXIES={"https": "http://proxy.example.com:3128"}
```

### Direct Configuration

```python
from pydantic import SecretStr

from archipy.configs.config_template import TelegramConfig

config = TelegramConfig(
    TOKEN=SecretStr("123456789:AAH..."),
    BASE_URL="https://api.telegram.org",
    TIMEOUT=30.0,
)
```

## Basic Usage

### Initializing the Adapter

Use the adapter as an async context manager so the HTTP client is closed deterministically.

```python
import logging

from archipy.adapters.telegram import TelegramBotAdapter

logger = logging.getLogger(__name__)

async with TelegramBotAdapter() as bot:
    me = await bot.get_me()
    logger.info("Connected as @%s", me.username)
```

### Sending Messages

```python
from archipy.models.types import TelegramParseMode

message = await bot.send_message(
    123456789,
    "<b>Deployment finished</b>",
    parse_mode=TelegramParseMode.HTML,
    disable_notification=True,
)
logger.info("Sent message %s", message.message_id)
```

Reply markup is passed as a Bot API-compatible mapping:

```python
keyboard = {
    "inline_keyboard": [
        [
            {"text": "Approve", "callback_data": "approve:42"},
            {"text": "Reject", "callback_data": "reject:42"},
        ],
    ],
}
await bot.send_message(123456789, "Ship release 6.2.2?", reply_markup=keyboard)
```

### Sending Files

A string is treated as a Telegram `file_id` or URL. Use a `Path` for a local upload or pass raw bytes.

```python
from pathlib import Path

await bot.send_photo(123456789, Path("chart.png"), caption="Weekly traffic")
await bot.send_document(123456789, Path("report.pdf"), caption="Quarterly report")
```

### Receiving Updates with Long Polling

```python
async with TelegramBotAdapter() as bot:
    offset = None
    while True:
        updates = await bot.get_updates(offset=offset, timeout=30)
        for update in updates:
            offset = update.update_id + 1
            if update.message and update.message.text:
                await bot.send_message(update.message.chat.id, f"Echo: {update.message.text}")
```

> **Tip:** Long polling is convenient for development. For production, prefer a webhook so updates arrive without a
> persistent polling connection.

### Receiving Updates with a Webhook

```python
await bot.set_webhook(
    "https://bot.example.com/telegram",
    secret_token="replace-with-a-random-secret",
    allowed_updates=["message", "callback_query"],
)
info = await bot.get_webhook_info()
logger.info("Webhook %s has %s pending updates", info.url, info.pending_update_count)
```

Verify the `X-Telegram-Bot-Api-Secret-Token` header in your webhook endpoint before parsing the update.

### Answering Callback Queries

```python
for update in await bot.get_updates(timeout=0):
    query = update.callback_query
    if query is not None:
        await bot.answer_callback_query(query.id, text="Saved", show_alert=False)
```

### Downloading Files

```python
from archipy.models.errors import FileTooLargeError

try:
    content = await bot.download_file(message.document.file_id, max_bytes=5 * 1024 * 1024)
except FileTooLargeError as error:
    logger.warning("File is larger than the allowed size: %s", error.additional_data)
```

## Advanced Usage

### Calling Other Bot API Methods

Methods without a typed wrapper remain available through `call_method`:

```python
commands = [
    {"command": "start", "description": "Start the bot"},
    {"command": "help", "description": "Show help"},
]
await bot.call_method("setMyCommands", {"commands": commands})
```

### Error Mapping

| Bot API failure | ArchiPy error |
|-----------------|---------------|
| 400 Bad Request | `InvalidArgumentError` |
| 401 Unauthorized | `InvalidTokenError` |
| 403 Forbidden | `PermissionDeniedError` |
| 404 Not Found | `NotFoundError` |
| 409 Conflict | `ConflictError` |
| 429 Too Many Requests | `RateLimitExceededError` with `retry_after` |
| 5xx Server Error | `ServiceUnavailableError` |
| Timeout | `ConnectionTimeoutError` |
| Network failure | `NetworkError` |

ArchiPy error payloads do not contain the bot token, and response validation failures become `BadGatewayError`.
The token is part of the Bot API URL, so keep `httpx2` logging at `WARNING` or higher in production.

> **Note:** The adapter does not retry automatically: a retried send could duplicate a message if the response was
> lost. Catch `RateLimitExceededError` and wait for its `retry_after` before deciding whether to retry.

### Scope

The adapter is async-only and wraps the Bot API from `httpx2.AsyncClient`. Typed methods cover bot identity, updates,
webhooks, text and document/photo messages, callback queries, and downloads. Methods without a typed wrapper are
available through `call_method`. Its typed methods accept Bot API arguments directly rather than request DTOs,
because Telegram sends most parameters as optional method arguments. A synchronous client is not provided.

## See Also

- [Adapters Overview](index.md)
- [Telegram API Reference](../../api_reference/adapters/telegram.md)
- [Error Handling](../error_handling.md)
- [Configuration Management](../config_management.md)
- [BDD Testing](../testing_strategy.md)
