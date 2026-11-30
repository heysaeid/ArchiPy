"""Parsing helpers for Rubika webhook payloads."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from pydantic import ValidationError

from archipy.models.dtos.rubika import RubikaInlineMessage, RubikaUpdate
from archipy.models.errors import InvalidArgumentError


def parse_update(body: Mapping[str, Any]) -> RubikaUpdate:
    """Parse the body of a ``receiveUpdate`` webhook request.

    Args:
        body: Decoded JSON body posted by Rubika, shaped as ``{"update": {...}}``.

    Returns:
        The validated update.

    Raises:
        InvalidArgumentError: If the envelope or the update payload is invalid.
    """
    payload = body.get("update")
    if not isinstance(payload, Mapping):
        raise InvalidArgumentError(argument_name="body.update")
    try:
        return RubikaUpdate.model_validate(payload)
    except ValidationError as e:
        raise InvalidArgumentError(argument_name="body.update") from e


def parse_inline_message(body: Mapping[str, Any]) -> RubikaInlineMessage:
    """Parse the body of a ``receiveInlineMessage`` webhook request.

    Args:
        body: Decoded JSON body posted by Rubika, shaped as ``{"inline_message": {...}}``.

    Returns:
        The validated inline-message event.

    Raises:
        InvalidArgumentError: If the envelope or the inline-message payload is invalid.
    """
    payload = body.get("inline_message")
    if not isinstance(payload, Mapping):
        raise InvalidArgumentError(argument_name="body.inline_message")
    try:
        return RubikaInlineMessage.model_validate(payload)
    except ValidationError as e:
        raise InvalidArgumentError(argument_name="body.inline_message") from e
