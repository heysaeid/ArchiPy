# archipy-bale

Bale Messenger bot adapter for [ArchiPy](https://github.com/SyntaxArc/ArchiPy).

The adapter implements the [Bale Bot API](https://docs.bale.ai/) over HTTPS and provides sync and async clients with
typed models for updates, messages, files, and keyboards.

```bash
uv add "archipy[bale]"
```

```python
from archipy.adapters.bale.adapters import BaleBotAdapter
from archipy.models.dtos.bale_dtos import BaleSendMessageRequestDTO

with BaleBotAdapter() as bot:
    me = bot.get_me()
    bot.send_message(BaleSendMessageRequestDTO(chat_id=123456789, text=f"سلام از {me.first_name}"))
```
