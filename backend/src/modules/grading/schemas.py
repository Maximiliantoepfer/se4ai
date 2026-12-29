from datetime import datetime
from uuid import UUID

from pydantic import MISSING, BaseModel, ConfigDict, Field, StrictInt, computed_field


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


class AssessmentItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    criterion_id: UUID
    reviewer_points: int | None
    reviewer_comment: str | None


class AssessmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_version_id: UUID
    catalog_id: UUID
    status: str
    created_at: datetime
    submitted_at: datetime | None


class AssessmentDetailResponse(AssessmentResponse):
    items: list[AssessmentItemResponse]

    @computed_field
    @property
    def total_points(self) -> int:
        return sum(item.reviewer_points or 0 for item in self.items)
