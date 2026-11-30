---
title: Rubika Bot Adapter Tutorial
description: Build Rubika messaging bots with the ArchiPy Rubika Bot API adapter.
---

# Rubika Bot Adapter Tutorial

The Rubika adapter wraps the [official Rubika Bot API](https://rubika.ir/botapi) with typed request and response
models, synchronous and asynchronous clients, and ArchiPy error mapping. It covers the whole public API: messaging,
keypads, metadata, polls, groups and channels, long polling, webhooks, and file upload/download.

The adapter is transport only. Long-polling loops, command routing, and bot state belong to your application.

## Installation

```bash
uv add "archipy[rubika]"
```

## Configuration

The adapter reads the `RUBIKA` section of the global config. Create a bot with
[@BotFather](https://rubika.ir/BotFather) and copy its token.

### Environment Variables

```bash
RUBIKA__TOKEN=your-bot-token
RUBIKA__BASE_URL=https://botapi.rubika.ir/v3
RUBIKA__TIMEOUT=30
RUBIKA__PROXIES=
```

`RUBIKA__PROXIES` accepts a mapping such as `{"https": "http://proxy:8080"}`; HTTPS is preferred, then HTTP,
then SOCKS5.

> **Warning:** The bot token is part of every Rubika request URL. Keep `httpx2` logging at `WARNING` or higher in
> production so the token never reaches application logs.


### Direct Configuration

```python
from pydantic import SecretStr

from archipy.adapters.rubika import RubikaBotAdapter
from archipy.configs.config_template import RubikaConfig

config = RubikaConfig(TOKEN=SecretStr("your-bot-token"), TIMEOUT=20)
adapter = RubikaBotAdapter(config)
```

Pass `config` to the adapter for a one-off client, or register it globally with
`BaseConfig.set_global()` so every component reads the same `RUBIKA` section.

## Basic Usage

### Send a Message

```python
import logging

from archipy.adapters.rubika import RubikaBotAdapter
from archipy.models.dtos.rubika import SendMessageRequestDTO

logger = logging.getLogger(__name__)

with RubikaBotAdapter() as adapter:
    result = adapter.send_message(SendMessageRequestDTO(chat_id="u123", text="سلام"))
    logger.info("sent message %s", result.message_id)
```

### Send a Keypad and Formatted Text

Rubika keypads are rows of typed buttons. Formatting is described by UTF-16 offsets in `RubikaMetadata`.

```python
from archipy.adapters.rubika import RubikaBotAdapter
from archipy.models.dtos.rubika import (
    RubikaButton,
    RubikaKeypad,
    RubikaKeypadRow,
    RubikaMetadata,
    RubikaMetadataPart,
    SendMessageRequestDTO,
)
from archipy.models.types.rubika_types import (
    RubikaButtonType,
    RubikaChatKeypadType,
    RubikaMetadataType,
)

keypad = RubikaKeypad(
    rows=[
        RubikaKeypadRow(
            buttons=[
                RubikaButton(id="approve", type=RubikaButtonType.SIMPLE, button_text="تایید"),
                RubikaButton(id="reject", type=RubikaButtonType.SIMPLE, button_text="رد"),
            ],
        ),
    ],
    resize_keyboard=True,
)
metadata = RubikaMetadata(
    meta_data_parts=[RubikaMetadataPart(type=RubikaMetadataType.BOLD, from_index=0, length=6)],
)

with RubikaBotAdapter() as adapter:
    adapter.send_message(
        SendMessageRequestDTO(chat_id="u123", text="Deploy to production?", inline_keypad=keypad, metadata=metadata),
    )
```

Use `inline_keypad` for glass buttons under a message, or `chat_keypad` with
`chat_keypad_type=RubikaChatKeypadType.NEW` for the keyboard below the chat input. Remove it with
`adapter.edit_chat_keypad(chat_id, RubikaChatKeypadType.REMOVE)`.

### Receive Updates by Long Polling

Use the previous `next_offset_id` as `offset_id`; persist it if updates must survive a restart.

```python
import logging
import time

from archipy.adapters.rubika import RubikaBotAdapter
from archipy.models.dtos.rubika import GetUpdatesRequestDTO

logger = logging.getLogger(__name__)

with RubikaBotAdapter() as adapter:
    offset: str | None = None
    while True:
        batch = adapter.get_updates(GetUpdatesRequestDTO(offset_id=offset, limit=50))
        for update in batch.updates:
            if update.new_message is not None and update.new_message.text:
                logger.info("chat=%s text=%s", update.chat_id, update.new_message.text)
        offset = batch.next_offset_id or offset
        time.sleep(1)
```

### Receive Updates by Webhook

Register one endpoint per event kind:

```python
import logging

from archipy.adapters.rubika import RubikaBotAdapter
from archipy.models.dtos.rubika import UpdateBotEndpointsRequestDTO
from archipy.models.types.rubika_types import RubikaEndpointType

logger = logging.getLogger(__name__)

with RubikaBotAdapter() as adapter:
    result = adapter.update_bot_endpoints(
        UpdateBotEndpointsRequestDTO(url="https://bot.example.com/rubika", type=RubikaEndpointType.RECEIVE_UPDATE),
    )
    logger.info("webhook status: %s", result.status)
```

Parse the posted body with the webhook helpers:

```python
import logging
from collections.abc import Mapping

from archipy.adapters.rubika import parse_inline_message, parse_update

logger = logging.getLogger(__name__)


def handle_update(body: Mapping[str, object]) -> None:
    update = parse_update(body)  # {"update": {...}}
    logger.info("update type=%s chat=%s", update.type, update.chat_id)


def handle_inline_message(body: Mapping[str, object]) -> None:
    inline = parse_inline_message(body)  # {"inline_message": {...}}
    logger.info("button=%s chat=%s", inline.aux_data.button_id if inline.aux_data else None, inline.chat_id)
```

Both helpers raise `InvalidArgumentError` when the envelope or payload does not match the API schema.

## Advanced Usage

### Async Client

```python
import asyncio
import logging

from archipy.adapters.rubika import AsyncRubikaBotAdapter
from archipy.models.dtos.rubika import SendMessageRequestDTO

logger = logging.getLogger(__name__)


async def notify() -> None:
    async with AsyncRubikaBotAdapter() as adapter:
        result = await adapter.send_message(SendMessageRequestDTO(chat_id="u123", text="async hello"))
        logger.info("sent message %s", result.message_id)


asyncio.run(notify())
```

### Upload and Send a File

Rubika uploads are a two-step flow: reserve a URL, upload the bytes, then send the returned `file_id`.

```python
from pathlib import Path

from archipy.adapters.rubika import RubikaBotAdapter
from archipy.models.dtos.rubika import SendFileRequestDTO
from archipy.models.types.rubika_types import RubikaFileType

path = Path("report.pdf")
with RubikaBotAdapter() as adapter:
    upload = adapter.request_send_file(RubikaFileType.FILE)
    uploaded = adapter.upload_file(upload.upload_url, path.name, path.read_bytes())
    adapter.send_file(SendFileRequestDTO(chat_id="u123", file_id=uploaded.file_id, text="Report"))
```

Images, voice notes, videos, music, and GIFs use the matching `RubikaFileType` value.

### Groups and Channels

```python
from archipy.adapters.rubika import RubikaBotAdapter
from archipy.models.dtos.rubika import RubikaBotCommand, SetCommandsRequestDTO

with RubikaBotAdapter() as adapter:
    adapter.get_chat("g123")
    adapter.ban_chat_member("g123", "u456")
    adapter.unban_chat_member("g123", "u456")
    adapter.set_commands(SetCommandsRequestDTO(bot_commands=[RubikaBotCommand(command="start", description="Start")]))
```

The bot must be an admin to read all group messages or to ban members.

### Error Mapping

| Rubika outcome | ArchiPy error |
|---|---|
| HTTP 400 | `InvalidArgumentError` |
| HTTP 401 | `InvalidTokenError` |
| HTTP 403 | `PermissionDeniedError` |
| HTTP 404 | `NotFoundError` |
| HTTP 429 | `RateLimitExceededError` with `retry_after` |
| HTTP 5xx | `ServiceUnavailableError` |
| Timeout | `ConnectionTimeoutError` |
| Unreachable host | `NetworkError` |
| HTTP 200 with `"status" != "OK"` | `FailedPreconditionError` |
| Malformed or unexpected response | `BadGatewayError` |

API-level failures keep the Rubika `error_code` and `error_message` in `additional_data`.

### Scope

The adapter is transport only: it covers the public Rubika Bot API, including requests, responses, files, keypads, and
webhook payload parsing. Multi-parameter operations take typed request DTOs. Long-polling loops, command routing, and
bot state belong to the application.

## See Also

- [API Reference - Rubika](../../api_reference/adapters/rubika.md)
- [Adapters Overview](index.md)
- [Error Handling](../error_handling.md)
- [Configuration Management](../config_management.md)
- [BDD Testing](../testing_strategy.md)
