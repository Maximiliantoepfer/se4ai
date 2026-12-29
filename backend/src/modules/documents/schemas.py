from datetime import datetime
from uuid import UUID

from pydantic import MISSING, BaseModel, ConfigDict, Field


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    seminar_id: UUID
    title: str
    active_version_id: UUID | None


class DocumentDetailResponse(DocumentResponse):
    student_name: str | None
    created_at: datetime
    updated_at: datetime


class DocumentUpdateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str | MISSING = Field(default=MISSING, min_length=1)
    active_version_id: UUID | MISSING = Field(
        default=MISSING, description="Verarbeitete Version für den Standarddownload auswählen."
    )
    student_name: str | None | MISSING = Field(
        default=MISSING,
        min_length=1,
        description="Ein neuer Name löst die Verarbeitung aller Versionen aus. "
        "`null` entfernt den Namen und erhält die bisherige Anonymisierung.",
    )


class DocumentUploadResponse(BaseModel):
    document_id: UUID
    version_id: UUID
    version_number: int
    status: str
    index_status: str


class DocumentVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    version_number: int
    original_filename: str
    created_at: datetime
    status: str
    index_status: str


class DocumentSearchRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    query: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=20, strict=True)


class SourceAnchorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    page_number: int
    paragraph_number: int | None
    bounding_boxes: list[list[float]]


class AnonymizedBlock(BaseModel):
    text: str
    source_anchor: SourceAnchorResponse


class DocumentSearchResult(BaseModel):
    chunk_index: int
    text: str
    score: float
    source_anchors: list[SourceAnchorResponse]
