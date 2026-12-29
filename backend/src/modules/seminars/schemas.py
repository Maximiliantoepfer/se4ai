from datetime import datetime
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


class EvaluationCriterionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    position: int
    name: str
    description: str
    max_points: int
    guidance: str | None
    additional_context: dict | None


class EvaluationCatalogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    seminar_id: UUID
    name: str
    version_number: int
    created_at: datetime


class EvaluationCatalogDetailResponse(EvaluationCatalogResponse):
    criteria: list[EvaluationCriterionResponse]
