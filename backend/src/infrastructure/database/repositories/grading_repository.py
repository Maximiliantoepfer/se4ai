from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models import Assessment, AssessmentItem, DocumentVersion, EvaluationCatalog


class GradingRepository:
    def __init__(self, session: Session):
        self.session = session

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

    def get_by_id(self, assessment_id: str) -> Assessment | None:
        return self.session.get(Assessment, assessment_id, options=[selectinload(Assessment.items)])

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
