"""Response DTOs for the Rubika Bot API."""

from pydantic import Field

from archipy.models.dtos.rubika.models import RubikaDTO, RubikaUpdate


class MessageIdResponseDTO(RubikaDTO):
    """Identifier of a message created by a send operation."""

    message_id: str = Field(..., min_length=1)


class ForwardMessageResponseDTO(RubikaDTO):
    """Identifier of the copy created by ``forwardMessage``."""

    new_message_id: str = Field(..., min_length=1)


class GetUpdatesResponseDTO(RubikaDTO):
    """Batch of updates and the offset to use for the next poll."""

    updates: list[RubikaUpdate] = Field(default_factory=list)
    next_offset_id: str | None = None


class UploadUrlResponseDTO(RubikaDTO):
    """Temporary URL where a file must be uploaded."""

    upload_url: str = Field(..., min_length=1)


class FileIdResponseDTO(RubikaDTO):
    """Identifier of a file uploaded to Rubika."""

    file_id: str = Field(..., min_length=1)


class FileDownloadResponseDTO(RubikaDTO):
    """Temporary URL from which a file can be downloaded."""

    download_url: str = Field(..., min_length=1)


class EndpointUpdateResponseDTO(RubikaDTO):
    """Result of ``updateBotEndpoints`` (``Done`` or ``InvalidUrl``)."""

    status: str = Field(..., min_length=1)
