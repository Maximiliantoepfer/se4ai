from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SeminarCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1)
    semester: str = Field(min_length=1)
    description: str | None = None


class SeminarCreateResponse(BaseModel):
    seminar_id: UUID


class SeminarResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    semester: str
    description: str | None
