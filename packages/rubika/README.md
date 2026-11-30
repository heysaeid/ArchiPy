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
import logging

from archipy.adapters.rubika import RubikaBotAdapter
from archipy.models.dtos.rubika import SendMessageRequestDTO

logger = logging.getLogger(__name__)

with RubikaBotAdapter() as adapter:
    message = adapter.send_message(SendMessageRequestDTO(chat_id="u123", text="سلام"))
    logger.info("sent message %s", message.message_id)
```

The adapter reads its settings from the `RUBIKA` section of the global config, for example
`RUBIKA__TOKEN` and `RUBIKA__TIMEOUT` environment variables.

Classes in `archipy.adapters.rubika`: `RubikaBotAdapter`, `AsyncRubikaBotAdapter`, `RubikaBotPort`,
`AsyncRubikaBotPort`, and the webhook parsers. DTOs live in `archipy.models.dtos.rubika`.

See the [Rubika tutorial](https://syntaxarc.github.io/ArchiPy/tutorials/adapters/rubika/) for the full API.
