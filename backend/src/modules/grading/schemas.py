from datetime import datetime
from uuid import UUID

from pydantic import MISSING, BaseModel, ConfigDict, Field, StrictInt, computed_field

from ..documents.schemas import AnonymizedBlock


class AssessmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    catalog_id: UUID


class AssessmentItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    criterion_id: UUID
    reviewer_points: StrictInt | None | MISSING = MISSING
    reviewer_comment: str | None | MISSING = MISSING


class AssessmentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[AssessmentItemUpdate] = Field(min_length=1)


class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    text: str = Field(min_length=1)
    block_indices: list[int] = Field(min_length=1)


class CriterionSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    findings: list[Finding]


class CriterionRating(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    points: int | None
    reasoning: str = Field(min_length=1)
    block_indices: list[int]


class GeneratedAssessmentItem(BaseModel):
    criterion_id: UUID
    points: int | None
    reasoning: str
    sources: list[AnonymizedBlock]


class AssessmentItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    criterion_id: UUID
    reviewer_points: int | None
    reviewer_comment: str | None
    ai_points: int | None
    ai_reasoning: str | None
    ai_sources: list[AnonymizedBlock] | None


class AssessmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_version_id: UUID
    catalog_id: UUID
    status: str
    created_at: datetime
    submitted_at: datetime | None
    completed_at: datetime | None


class AssessmentDetailResponse(AssessmentResponse):
    ai_provider: str | None
    ai_model: str | None
    prompt_version: str | None
    items: list[AssessmentItemResponse]

    @computed_field
    @property
    def total_points(self) -> int:
        return sum(item.reviewer_points or 0 for item in self.items)
