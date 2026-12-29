from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    seminar_id: UUID
    title: str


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
