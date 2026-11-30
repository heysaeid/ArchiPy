---
title: Bale Messenger Adapter Tutorial
description: Build Bale Messenger bots with the ArchiPy Bale Bot API adapter.
---

# Bale Messenger Adapter Tutorial

This tutorial shows how to use ArchiPy's Bale Bot API adapter. It covers configuration, sending messages and files,
receiving updates through long polling or webhooks, and mapping Bale failures to ArchiPy domain errors.

The adapter follows the [Bale Bot API](https://docs.bale.ai/) which is based on the Telegram Bot API with a smaller
surface and a few Bale-specific additions.

## Installation

```bash
uv add "archipy[bale]"
```

## Configuration

### Environment Variables

```bash
BALE__TOKEN=123456789:your_bot_token
BALE__BASE_URL=https://tapi.bale.ai
BALE__BUSINESS_MODE=false
BALE__TIMEOUT=30
BALE__PROXIES=
```

Create a bot and obtain its token from [@botfather](https://ble.ir/botfather) in Bale.

### Direct Configuration

```python
from archipy.configs.config_template import BaleConfig

config = BaleConfig(
    TOKEN="123456789:your_bot_token",
    TIMEOUT=15,
)
```

> **Warning:** The bot token is part of every Bale request URL. Keep `httpx2` logging at `WARNING` or higher in
> production so the token never reaches application logs.

## Basic Usage

### Fetch the Bot Identity

```python
import logging

from archipy.adapters.bale import BaleBotAdapter

logger = logging.getLogger(__name__)

with BaleBotAdapter() as bot:
    me = bot.get_me()
    logger.info("Connected as %s (@%s)", me.first_name, me.username)
```

### Send a Message with an Inline Keyboard

```python
import logging

from archipy.adapters.bale import BaleBotAdapter
from archipy.models.dtos.bale import (
    BaleInlineKeyboardButtonDTO,
    BaleInlineKeyboardMarkupDTO,
    BaleSendMessageRequestDTO,
)

logger = logging.getLogger(__name__)

keyboard = BaleInlineKeyboardMarkupDTO(
    inline_keyboard=[
        [
            BaleInlineKeyboardButtonDTO(text="تایید", callback_data="confirm", style="success"),
            BaleInlineKeyboardButtonDTO(text="لغو", callback_data="cancel", style="danger"),
        ],
    ],
)

request = BaleSendMessageRequestDTO(
    chat_id=123456789,
    text="سفارش خود را تایید کنید.",
    reply_markup=keyboard,
)

with BaleBotAdapter() as bot:
    message = bot.send_message(request)
    logger.info("Sent message %s", message.message_id)
```

Bale formats message text as Markdown. The API does not expose a `parse_mode` parameter, so there is nothing to set on
the request.

### Receive Updates with Long Polling

```python
import logging

from archipy.adapters.bale import BaleBotAdapter
from archipy.models.dtos.bale import BaleGetUpdatesRequestDTO

logger = logging.getLogger(__name__)

with BaleBotAdapter() as bot:
    offset = None
    while True:
        updates = bot.get_updates(BaleGetUpdatesRequestDTO(offset=offset, timeout=20))
        for update in updates:
            offset = update.update_id + 1
            if update.message is not None:
                logger.info("Message from %s: %s", update.message.chat.id, update.message.text)
            if update.callback_query is not None:
                logger.info("Callback: %s", update.callback_query.data)
```

> **Note:** After a user taps an inline button, Bale keeps the button pending until the bot calls
> `answerCallbackQuery`, even when no notification text is needed.

> **Note:** Keep `BALE__TIMEOUT` comfortably above the `getUpdates` timeout. The HTTP read timeout covers the whole
> long-poll wait, so a 30-second poll with a 30-second client timeout can time out just before Bale replies.

### Answer a Callback

```python
import logging

from archipy.adapters.bale import BaleBotAdapter
from archipy.models.dtos.bale import BaleAnswerCallbackQueryRequestDTO

logger = logging.getLogger(__name__)

with BaleBotAdapter() as bot:
    bot.answer_callback_query(
        BaleAnswerCallbackQueryRequestDTO(
            callback_query_id="callback-id",
            text="درخواست شما ثبت شد.",
            show_alert=False,
        ),
    )
```

## Advanced Usage

### Upload and Download Files

Send a local file with a typed `BaleInputFileDTO`:

```python
import logging
from pathlib import Path

from archipy.adapters.bale import BaleBotAdapter
from archipy.models.dtos.bale import BaleInputFileDTO, BaleSendMediaRequestDTO

logger = logging.getLogger(__name__)

request = BaleSendMediaRequestDTO(
    chat_id=123456789,
    media=BaleInputFileDTO(
        filename="report.pdf",
        content=Path("report.pdf").read_bytes(),
        mime_type="application/pdf",
    ),
    caption="گزارش نهایی",
)

with BaleBotAdapter() as bot:
    message = bot.send_document(request)
    logger.info("Uploaded document as message %s", message.message_id)
```

Download a file by `file_id`:

```python
import logging

from archipy.adapters.bale import BaleBotAdapter

logger = logging.getLogger(__name__)

with BaleBotAdapter() as bot:
    content = bot.download_file("file-id-from-an-update")
    logger.info("Downloaded %s bytes", len(content))
```

Bale accepts `file_id`, an HTTPS URL, or a multipart upload. Uploaded images are limited to 10 MB and other files to
50 MB; downloads are limited to 20 MB.

### Receive Updates Through a Webhook

```python
import logging

from archipy.adapters.bale import BaleBotAdapter
from archipy.models.dtos.bale import BaleSetWebhookRequestDTO

logger = logging.getLogger(__name__)

with BaleBotAdapter() as bot:
    bot.set_webhook(BaleSetWebhookRequestDTO(url="https://bot.example.com/bale/webhook"))
    logger.info("Webhook registered")
```

Bale only delivers webhooks over HTTPS on ports 443 and 88; the request model rejects other URLs before any HTTP call.
Parse the request body with the same models used by polling:

```python
from archipy.models.dtos.bale import BaleUpdateDTO

payload = {"update_id": 1, "message": {"message_id": 5, "date": 1700000000, "chat": {"id": 7, "type": "private"}}}
update = BaleUpdateDTO.model_validate(payload)
```

### Use the Async Adapter

```python
import asyncio
import logging

from archipy.adapters.bale import AsyncBaleBotAdapter

logger = logging.getLogger(__name__)


async def main() -> None:
    async with AsyncBaleBotAdapter() as bot:
        me = await bot.get_me()
        logger.info("Connected as %s", me.first_name)


asyncio.run(main())
```

### Business API

Set `BALE__BUSINESS_MODE=true` to send requests through `https://tapi.bale.ai/business/bot<token>`. The business path
supports a limited method set (`getMe`, `sendMessage`, `forwardMessage`, `sendPhoto`, `sendVideo`, `sendAudio`,
`sendDocument`) and only accepts private chats and `file_id` media references. Use the regular bot API for all other
methods.

### Error Mapping

| Bale response           | ArchiPy error                 |
|-------------------------|-------------------------------|
| `401 Unauthorized`      | `InvalidTokenError`           |
| `403 Forbidden`         | `PermissionDeniedError`       |
| `404 Not Found`         | `NotFoundError`               |
| `409 Conflict`          | `ConflictError`               |
| `420 Flood` / `429`     | `RateLimitExceededError`      |
| `5xx`                   | `ServiceUnavailableError`     |
| Timeout                 | `ConnectionTimeoutError`      |
| Network failure         | `NetworkError`                |
| Invalid response body   | `BadGatewayError`             |

`RateLimitExceededError` carries Bale's `retry_after` value in `additional_data`, so callers can wait before retrying.
The adapter never retries automatically; retry policy belongs to the application.

### Scope

The adapter covers the core bot surface: identity, long polling, webhooks, text and media messages, edits, deletes,
callbacks, file download, chat lookup, and the command menu. Multi-parameter operations take typed request DTOs.
Sticker management, group administration, forum topic management, media groups, and wallet payments are not exposed
yet; payment update types are still modeled so `BaleUpdateDTO` can parse them without losing data.

## See Also

- [Adapter Tutorials](index.md)
- [Bale API Reference](../../api_reference/adapters/bale.md)
- [Error Handling](../error_handling.md)
- [Configuration Management](../config_management.md)
- [Testing Strategy](../testing_strategy.md)
