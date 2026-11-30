# archipy-telegram

Telegram Bot API adapter for [ArchiPy](https://syntaxarc.github.io/ArchiPy/): messaging, updates, webhooks, and files.

## Install

Install it through the core extra, which pins this package to the matching ArchiPy version:

```bash
uv add "archipy[telegram]"
```

## Usage

```python
from archipy.adapters.telegram.adapters import TelegramBotAdapter

async with TelegramBotAdapter() as bot:
    me = await bot.get_me()
    await bot.send_message(me.id, "Hello from ArchiPy")
```

The adapter reads its settings from the `TELEGRAM` section of the global config, for example `TELEGRAM__BOT_TOKEN` and
`TELEGRAM__BASE_URL` environment variables.

Classes in `archipy.adapters.telegram.adapters`: `TelegramBotAdapter`.

See the [Telegram tutorial](https://syntaxarc.github.io/ArchiPy/tutorials/adapters/telegram/) for the full API.
