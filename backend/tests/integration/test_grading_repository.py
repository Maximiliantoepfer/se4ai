import pytest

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
