"""Rubika bot adapter package."""

__lazy_modules__ = ["archipy.adapters.rubika.adapters"]

from archipy.adapters.rubika.adapters import AsyncRubikaBotAdapter, RubikaBotAdapter
from archipy.adapters.rubika.ports import AsyncRubikaBotPort, RubikaBotPort
from archipy.adapters.rubika.webhooks import parse_inline_message, parse_update

__all__ = [
    "AsyncRubikaBotAdapter",
    "AsyncRubikaBotPort",
    "RubikaBotAdapter",
    "RubikaBotPort",
    "parse_inline_message",
    "parse_update",
]
