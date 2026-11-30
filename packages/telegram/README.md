# archipy-telegram

Telegram Bot API adapter for [ArchiPy](https://syntaxarc.github.io/ArchiPy/): messaging, updates, webhooks, and files.

## Install

Install it through the core extra, which pins this package to the matching ArchiPy version:

```bash
uv add "archipy[telegram]"
```

## Usage

```python
import asyncio
import logging

from archipy.adapters.telegram import TelegramBotAdapter

logger = logging.getLogger(__name__)


async def main() -> None:
    async with TelegramBotAdapter() as bot:
        me = await bot.get_me()
        await bot.send_message(me.id, "Hello from ArchiPy")
        logger.info("message sent")


asyncio.run(main())
```

The adapter reads its settings from the `TELEGRAM` section of the global config, for example `TELEGRAM__TOKEN` and
`TELEGRAM__BASE_URL` environment variables.

The adapter is async-only. Classes in `archipy.adapters.telegram`: `TelegramBotAdapter` and `TelegramBotPort`.
DTOs live in `archipy.models.dtos.telegram`.

See the [Telegram tutorial](https://syntaxarc.github.io/ArchiPy/tutorials/adapters/telegram/) for the full API.
