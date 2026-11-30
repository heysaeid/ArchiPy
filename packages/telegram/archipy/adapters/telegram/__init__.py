"""Telegram bot adapter package."""

__lazy_modules__ = ["archipy.adapters.telegram.adapters"]

from archipy.adapters.telegram.adapters import TelegramBotAdapter
from archipy.adapters.telegram.ports import TelegramBotPort

__all__ = [
    "TelegramBotAdapter",
    "TelegramBotPort",
]
