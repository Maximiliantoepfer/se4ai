from pydantic import MISSING
from sqlalchemy.orm import Session, sessionmaker

from ...core.exceptions import RandnotizError
from ...infrastructure.database.database import utc_now
from ...infrastructure.database.models import Assessment, DocumentVersion
from ...infrastructure.database.repositories.document_repository import DocumentRepository
from ...infrastructure.database.repositories.grading_repository import GradingRepository
from ...infrastructure.database.repositories.seminar_repository import SeminarRepository
from .schemas import AssessmentDetailResponse, AssessmentResponse, AssessmentUpdate


class GradingNotFound(RandnotizError):
    pass


class GradingConflict(RandnotizError):
    pass


class InvalidAssessment(RandnotizError):
    pass


def _version(session: Session, document_id: str, version_id: str) -> DocumentVersion:
    version = DocumentRepository(session).get_version(version_id)
    if version is None or version.document_id != document_id:
        raise GradingNotFound("Dokumentversion nicht gefunden.")
    return version


def _assessment(session: Session, assessment_id: str, *, edit: bool = False) -> Assessment:
    repository = GradingRepository(session)
    if edit:
        repository.begin_write()
    assessment = repository.get_by_id(assessment_id)
    if assessment is None:
        raise GradingNotFound("Bewertung nicht gefunden.")
    if edit and assessment.status != "draft":
        raise GradingConflict("Die Eigenbewertung wurde bereits bestätigt.")
    return assessment


class GradingComponent:
    def __init__(self, session_factory: sessionmaker):
        self.session_factory = session_factory

    def create(self, document_id: str, version_id: str, catalog_id: str) -> AssessmentDetailResponse:
        with self.session_factory.begin() as session:
            repository = GradingRepository(session)
            repository.begin_write()
            version = _version(session, document_id, version_id)
            catalog = SeminarRepository(session).get_catalog(catalog_id)
            if catalog is None:
                raise GradingNotFound("Kriterienkatalog nicht gefunden.")
            if version.status != "ready":
                raise GradingConflict("Die Dokumentversion ist noch nicht erfolgreich verarbeitet.")
            try:
                assessment = repository.create(version, catalog)
            except ValueError as exc:
                raise GradingConflict("Der Kriterienkatalog gehört zu einem anderen Seminar.") from exc
            return AssessmentDetailResponse.model_validate(assessment)

    def get_by_version(self, document_id: str, version_id: str) -> list[AssessmentResponse]:
        with self.session_factory() as session:
            _version(session, document_id, version_id)
            assessments = GradingRepository(session).get_by_version(version_id)
            return [AssessmentResponse.model_validate(a) for a in assessments]

    def get_by_id(self, assessment_id: str) -> AssessmentDetailResponse:
        with self.session_factory() as session:
            return AssessmentDetailResponse.model_validate(_assessment(session, assessment_id))

    def update(self, assessment_id: str, data: AssessmentUpdate) -> AssessmentDetailResponse:
        with self.session_factory.begin() as session:
            assessment = _assessment(session, assessment_id, edit=True)
            catalog = SeminarRepository(session).get_catalog(assessment.catalog_id)
            limits = {c.id: c.max_points for c in catalog.criteria}
            items = {item.criterion_id: item for item in assessment.items}
            for change in data.items:
                item = items.pop(str(change.criterion_id), None)
                if item is None:
                    raise InvalidAssessment("Unbekanntes oder doppeltes Kriterium.")
                points = change.reviewer_points
                if points is not MISSING:
                    maximum = limits[item.criterion_id]
                    if points is not None and not 0 <= points <= maximum:
                        raise InvalidAssessment(f"Erlaubt sind 0 bis {maximum} Punkte.")
                    item.reviewer_points = points
                if change.reviewer_comment is not MISSING:
                    item.reviewer_comment = change.reviewer_comment
            return AssessmentDetailResponse.model_validate(assessment)

    def submit(self, assessment_id: str) -> AssessmentDetailResponse:
        with self.session_factory.begin() as session:
            assessment = _assessment(session, assessment_id, edit=True)
            if any(item.reviewer_points is None for item in assessment.items):
                raise GradingConflict("Bitte alle Kriterien bewerten.")
            assessment.status = "submitted"
            assessment.submitted_at = utc_now()
            return AssessmentDetailResponse.model_validate(assessment)
