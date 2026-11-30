# archipy-rubika

Rubika messaging bot adapter for [ArchiPy](https://syntaxarc.github.io/ArchiPy/): the official
[Rubika Bot API](https://rubika.ir/botapi), with typed DTOs and sync/async clients.

## Install

Install it through the core extra, which pins this package to the matching ArchiPy version:

```bash
uv add "archipy[rubika]"
```

## Usage

```python
from archipy.adapters.messaging.rubika import RubikaBotAdapter, SendMessageRequestDTO

with RubikaBotAdapter() as adapter:
    message = adapter.send_message(SendMessageRequestDTO(chat_id="u123", text="سلام"))
    logger.info("sent message %s", message.message_id)
```

The adapter reads its settings from the `RUBIKA_BOT` section of the global config, for example
`RUBIKA_BOT__TOKEN` and `RUBIKA_BOT__TIMEOUT` environment variables.

Classes in `archipy.adapters.messaging.rubika`: `RubikaBotAdapter`, `AsyncRubikaBotAdapter`, `RubikaBotPort`,
`AsyncRubikaBotPort`, plus the DTOs and webhook parsers.

See the [Rubika tutorial](https://syntaxarc.github.io/ArchiPy/tutorials/adapters/rubika/) for the full API.
