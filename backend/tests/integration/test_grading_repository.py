import pytest
from sqlalchemy.exc import IntegrityError

from src.infrastructure.database.repositories.document_repository import DocumentRepository
from src.infrastructure.database.repositories.grading_repository import GradingRepository
from src.infrastructure.database.repositories.seminar_repository import SeminarRepository
from src.modules.seminars.catalog_parser import load_default_catalog


@pytest.fixture
def version(session):
    seminar = SeminarRepository(session).create("SE4AI", "WS 2026/27")
    documents = DocumentRepository(session)
    document = documents.create(seminar.id, "RAG")
    return documents.create_version(
        document, original_filename="rag.pdf", storage_key="v1.pdf", file_size=20, file_hash="a" * 64
    )


def test_create_assessment(session, version):
    catalog = SeminarRepository(session).create_catalog(version.seminar_id, "A", load_default_catalog())
    grading = GradingRepository(session)
    assessment_id = grading.create(version, catalog).id
    session.commit()

    assessment = grading.get_by_id(assessment_id)
    assert assessment.status == "draft"
    assert assessment.catalog_id == catalog.id
    assert grading.get_by_version(version.id) == [assessment]
    assert {item.criterion_id for item in assessment.items} == {c.id for c in catalog.criteria}


def test_rejects_catalog_from_another_seminar(session, version):
    seminars = SeminarRepository(session)
    other = seminars.create("Datenbanken", "WS 2026/27")
    catalog = seminars.create_catalog(other.id, "B", load_default_catalog())
    with pytest.raises(ValueError, match="same seminar"):
        GradingRepository(session).create(version, catalog)


@pytest.fixture
def report_data(session, version):
    catalog = SeminarRepository(session).create_catalog(version.seminar_id, "A", load_default_catalog())
    assessment = GradingRepository(session).create(version, catalog)
    return {
        "assessment_id": assessment.id,
        "sections": [
            {
                "criterion_id": assessment.items[0].criterion_id,
                "ai_text": "Gut begründet.",
                "edited_text": None,
                "source_anchor_ids": [],
            }
        ],
        "provider": "test",
        "model": "test-model",
        "prompt_version": "v1",
    }


def test_create_review_report(session, report_data):
    grading = GradingRepository(session)
    grading.create_report(**report_data)
    session.commit()

    report = grading.get_report(report_data["assessment_id"])
    assert report.sections == report_data["sections"]
    assert (report.ai_provider, report.ai_model, report.prompt_version) == ("test", "test-model", "v1")
    assert report.created_at and report.finalized_at is None


def test_rejects_duplicate_review_report(session, report_data):
    grading = GradingRepository(session)
    grading.create_report(**report_data)
    with pytest.raises(IntegrityError, match="review_reports.assessment_id"):
        grading.create_report(**report_data)
