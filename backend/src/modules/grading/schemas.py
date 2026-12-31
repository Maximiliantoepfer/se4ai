from collections.abc import Iterable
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


class FinalAssessmentItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    criterion_id: UUID
    final_points: StrictInt | None | MISSING = MISSING
    final_comment: str | None | MISSING = MISSING


class FinalAssessmentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[FinalAssessmentItemUpdate] = Field(min_length=1)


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


class GeneratedReportSection(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    criterion_index: int
    text: str = Field(min_length=1)
    source_indices: list[int]


class GeneratedReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sections: list[GeneratedReportSection]


class ReviewReportSectionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    criterion_id: UUID
    edited_text: str | None = Field(min_length=1)


class ReviewReportUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sections: list[ReviewReportSectionUpdate] = Field(min_length=1)


class ReviewReportSection(BaseModel):
    criterion_id: UUID
    ai_text: str
    edited_text: str | None = None
    source_anchor_ids: list[UUID]


class ReviewReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    assessment_id: UUID
    sections: list[ReviewReportSection]
    ai_provider: str
    ai_model: str
    prompt_version: str
    created_at: datetime
    finalized_at: datetime | None


class AssessmentItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    criterion_id: UUID
    reviewer_points: int | None
    reviewer_comment: str | None
    ai_points: int | None
    ai_reasoning: str | None
    ai_sources: list[AnonymizedBlock] | None
    final_points: int | None
    final_comment: str | None

    @computed_field
    @property
    def point_difference(self) -> int | None:
        if self.ai_points is None or self.reviewer_points is None:
            return None
        return self.ai_points - self.reviewer_points


class AssessmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_version_id: UUID
    catalog_id: UUID
    status: str
    created_at: datetime
    submitted_at: datetime | None
    completed_at: datetime | None
    finalized_at: datetime | None


def _complete_total(points: Iterable[int | None]) -> int | None:
    total = 0
    for value in points:
        if value is None:
            return None
        total += value
    return total


class AssessmentDetailResponse(AssessmentResponse):
    ai_provider: str | None
    ai_model: str | None
    prompt_version: str | None
    items: list[AssessmentItemResponse]

    @computed_field
    @property
    def total_points(self) -> int:
        return sum(item.reviewer_points or 0 for item in self.items)

    @computed_field
    @property
    def ai_total_points(self) -> int | None:
        return _complete_total(item.ai_points for item in self.items)

    @computed_field
    @property
    def final_total_points(self) -> int | None:
        return _complete_total(item.final_points for item in self.items)

    @computed_field
    @property
    def total_point_difference(self) -> int | None:
        ai_total = self.ai_total_points
        return None if ai_total is None else ai_total - self.total_points
