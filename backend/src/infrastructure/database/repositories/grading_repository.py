from sqlalchemy import select
from sqlalchemy.orm import Session, contains_eager

from ..database import utc_now
from ..models import (
    Assessment,
    AssessmentItem,
    DocumentVersion,
    EvaluationCatalog,
    EvaluationCriterion,
    ReviewReport,
)


class GradingRepository:
    def __init__(self, session: Session):
        self.session = session

    def begin_write(self) -> None:
        # Lock before reading so a concurrent update cannot invalidate the status check.
        self.session.connection().exec_driver_sql("BEGIN IMMEDIATE")

    def create(self, version: DocumentVersion, catalog: EvaluationCatalog) -> Assessment:
        if version.seminar_id != catalog.seminar_id:
            raise ValueError("Document version and catalog must belong to the same seminar")

        assessment = Assessment(
            document_version_id=version.id,
            catalog_id=catalog.id,
            items=[AssessmentItem(criterion_id=criterion.id) for criterion in catalog.criteria],
        )
        self.session.add(assessment)
        self.session.flush()
        return assessment

    def complete(
        self,
        assessment: Assessment,
        results: list[dict],
        *,
        provider: str,
        model: str,
        prompt_version: str,
    ) -> None:
        by_criterion = {result["criterion_id"]: result for result in results}
        for item in assessment.items:
            result = by_criterion[item.criterion_id]
            item.ai_points = result["points"]
            item.ai_reasoning = result["reasoning"]
            item.ai_sources = result["sources"]
            item.final_points = item.reviewer_points
            item.final_comment = item.reviewer_comment

        assessment.ai_provider = provider
        assessment.ai_model = model
        assessment.prompt_version = prompt_version
        assessment.completed_at = utc_now()
        assessment.status = "completed"
        self.session.flush()

    def get_by_id(self, assessment_id: str) -> Assessment | None:
        query = (
            select(Assessment)
            .join(Assessment.items)
            .join(EvaluationCriterion)
            .options(contains_eager(Assessment.items))
            .where(Assessment.id == assessment_id)
            .order_by(EvaluationCriterion.position)
        )
        return self.session.scalars(query).unique().one_or_none()

    def get_by_version(self, version_id: str) -> list[Assessment]:
        query = select(Assessment).where(Assessment.document_version_id == version_id)
        return list(self.session.scalars(query.order_by(Assessment.created_at.desc())))

    def has_assessments(self, document_id: str, version_id: str | None = None) -> bool:
        query = (
            select(Assessment.id).join(DocumentVersion).where(DocumentVersion.document_id == document_id)
        )
        if version_id is not None:
            query = query.where(Assessment.document_version_id == version_id)
        return self.session.scalar(query.limit(1)) is not None

    def create_report(
        self,
        assessment_id: str,
        sections: list[dict],
        *,
        provider: str,
        model: str,
        prompt_version: str,
    ) -> ReviewReport:
        report = ReviewReport(
            assessment_id=assessment_id,
            sections=sections,
            ai_provider=provider,
            ai_model=model,
            prompt_version=prompt_version,
        )
        self.session.add(report)
        self.session.flush()
        return report

    def get_report(self, assessment_id: str) -> ReviewReport | None:
        return self.session.get(ReviewReport, assessment_id)
