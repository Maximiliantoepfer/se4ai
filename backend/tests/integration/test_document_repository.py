import pytest
from sqlalchemy.exc import IntegrityError

from src.infrastructure.database.models import SourceAnchor
from src.infrastructure.database.repositories.document_repository import DocumentRepository
from src.infrastructure.database.repositories.seminar_repository import SeminarRepository


def test_document_versions_and_sources(session):
    seminars = SeminarRepository(session)
    document_repository = DocumentRepository(session)
    seminar = seminars.create("Software Engineering for AI-Systems", "WS 2026/27")
    other = seminars.create("Datenbanken", "WS 2026/27")
    document = document_repository.create(seminar.id, "RAG")
    document_repository.create(other.id, "SQLite")
    assert document_repository.get_by_seminar(seminar.id) == [document]

    first = document_repository.create_version(
        document,
        original_filename="rag.pdf",
        storage_key="v1.pdf",
        file_size=20,
        file_hash="a" * 64,
    )
    second = document_repository.create_version(
        document,
        original_filename="rag.pdf",
        storage_key="v2.pdf",
        file_size=30,
        file_hash="b" * 64,
    )
    assert (first.version_number, second.version_number) == (1, 2)
    assert document.last_version_number == 2
    assert second.status == "uploaded"

    boxes = [[10, 20, 80, 35]]
    anchor = SourceAnchor(document_version_id=second.id, page_number=2, bounding_boxes=boxes)
    document_repository.create_source_anchors([anchor])
    document_repository.update_version_status(second.id, "ready", page_count=3)
    document_repository.set_active_version(second)
    session.commit()

    assert document_repository.get_active_version(document.id) == second
    assert document_repository.get_version(second.id).status == "ready"
    assert document_repository.get_source_anchors(first.id) == []
    assert document_repository.get_source_anchors(second.id)[0].bounding_boxes == boxes

    with pytest.raises(IntegrityError):
        second.version_number = first.version_number
        session.flush()


def test_document_requires_seminar(session):
    with pytest.raises(IntegrityError):
        DocumentRepository(session).create("missing", "RAG")
