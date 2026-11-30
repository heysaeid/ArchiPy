"""Response DTOs for the Bale Messenger Bot API."""

from __future__ import annotations

from archipy.models.dtos.base_dtos import BaseDTO


class BaleMessageIdDTO(BaseDTO):
    """Identifier returned by ``copyMessage``."""

    message_id: int


class BaleFileDTO(BaseDTO):
    """Metadata needed to download a file."""

    file_id: str
    file_unique_id: str
    file_size: int | None = None
    file_path: str | None = None


class BaleWebhookInfoDTO(BaseDTO):
    """Current webhook state."""

    url: str = ""


class BaleResponseParametersDTO(BaseDTO):
    """Retry hints attached to a failed Bale API response."""

    retry_after: int | None = None
