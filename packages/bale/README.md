# archipy-bale

Bale Messenger bot adapter for [ArchiPy](https://syntaxarc.github.io/ArchiPy/).

The adapter implements the [Bale Bot API](https://docs.bale.ai/) over HTTPS and provides sync and async clients with
typed models for updates, messages, files, and keyboards.

## Install

Install it through the core extra, which pins this package to the matching ArchiPy version:

```bash
uv add "archipy[bale]"
```

## Usage

```python
import logging

from archipy.adapters.bale import BaleBotAdapter
from archipy.models.dtos.bale import BaleSendMessageRequestDTO

logger = logging.getLogger(__name__)

with BaleBotAdapter() as bot:
    me = bot.get_me()
    bot.send_message(BaleSendMessageRequestDTO(chat_id=123456789, text=f"سلام از {me.first_name}"))
    logger.info("message sent")
```

The adapter reads its settings from the `BALE` section of the global config, for example `BALE__TOKEN` and
`BALE__TIMEOUT` environment variables.

Classes in `archipy.adapters.bale`: `BaleBotAdapter`, `AsyncBaleBotAdapter`, `BaleBotPort`, and `AsyncBaleBotPort`.
DTOs live in `archipy.models.dtos.bale`.

See the [Bale tutorial](https://syntaxarc.github.io/ArchiPy/tutorials/adapters/bale/) for the full API.
