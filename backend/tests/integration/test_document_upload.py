import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pytest
from sqlalchemy import event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from src.core.exceptions import DuplicatePDF
from src.infrastructure.database.repositories.document_repository import DocumentRepository
from src.infrastructure.database.repositories.seminar_repository import SeminarRepository
from src.infrastructure.objectstore.object_store import ObjectStore
from src.modules.documents.document_component import DocumentComponent, DocumentNotFound

FIXTURES = Path(__file__).parents[1] / "fixtures"
PDF = (FIXTURES / "text.pdf").read_bytes()


@pytest.fixture
def upload_setup(session, tmp_path, anonymizer):
    seminar_id = SeminarRepository(session).create("SE4AI", "WS 2026/27").id
    session.commit()
    document_component = DocumentComponent(
        sessionmaker(session.get_bind()), ObjectStore(tmp_path), anonymizer
    )
    return document_component, seminar_id


def test_upload_document(upload_setup, session, tmp_path):
    document_component, seminar_id = upload_setup
    result = document_component.upload(seminar_id, BytesIO(PDF), "rag.pdf")

    document_repository = DocumentRepository(session)
    document = document_repository.get_by_id(str(result.document_id))
    version = document_repository.get_version(str(result.version_id))
    assert document.seminar_id == seminar_id
    assert document.title == "rag"
    assert version.document_id == document.id
    assert version.version_number == result.version_number == 1
    assert version.status == result.status == "ready"
    assert version.original_filename == "rag.pdf"
    assert version.file_size == len(PDF)
    assert version.file_hash == sha256(PDF).hexdigest()
    assert version.storage_key == f"{document.seminar_id}/{document.id}/{version.id}/original.pdf"
    original = tmp_path / version.storage_key
    assert original.read_bytes() == PDF
    blocks = json.loads(original.with_name("anonymized.json").read_text(encoding="utf-8"))
    assert blocks[0] == {
        "source_anchor_id": document_repository.get_source_anchors(version.id)[0].id,
        "page_number": 1,
        "paragraph_number": 1,
        "kind": "heading",
        "text": "Grundlagen",
    }


def test_pdf_source_anchors(upload_setup, session):
    document_component, seminar_id = upload_setup
    result = document_component.upload(seminar_id, BytesIO(PDF), "rag.pdf")
    repository = DocumentRepository(session)
    version_id = str(result.version_id)
    anchors = repository.get_source_anchors(version_id)

    assert repository.get_version(version_id).page_count == 2
    assert [(a.page_number, a.paragraph_number) for a in anchors] == [(1, 1), (1, 2), (2, 1)]
    assert anchors[0].bounding_boxes[0] == pytest.approx([30, 37.312, 119.792, 53.312])


def test_reprocess_version(upload_setup, session, tmp_path):
    document_component, seminar_id = upload_setup
    first = document_component.upload(seminar_id, BytesIO(PDF), "rag.pdf", student_name="Grundlagen")
    document_id, version_id = str(first.document_id), str(first.version_id)
    second = document_component.upload_version(document_id, BytesIO(PDF + b"\n"), "v2.pdf")
    repository = DocumentRepository(session)
    folder = tmp_path / seminar_id / document_id
    path = folder / version_id / "anonymized.json"
    other = folder / str(second.version_id) / "anonymized.json"
    unchanged = other.read_bytes()
    assert json.loads(unchanged)[0]["text"] == "<STUDENT>"
    path.unlink()
    repository.replace_source_anchors(version_id, [])
    repository.update_version_status(version_id, "uploaded")
    session.commit()

    assert document_component.process_version(document_id, version_id) == first
    previous = path.read_bytes()
    assert json.loads(previous)[0]["text"] == "<STUDENT>"
    document_component.process_version(document_id, version_id)
    anchors = repository.get_source_anchors(version_id)
    assert len(anchors) == 3
    assert path.read_bytes() != previous
    assert [b["source_anchor_id"] for b in json.loads(path.read_bytes())] == [a.id for a in anchors]
    assert other.read_bytes() == unchanged
    assert len(repository.get_source_anchors(str(second.version_id))) == 3


def test_pdf_without_text(upload_setup, session):
    document_component, seminar_id = upload_setup
    with (FIXTURES / "no_text.pdf").open("rb") as file:
        result = document_component.upload(seminar_id, file, "no_text.pdf")
    repository = DocumentRepository(session)
    version = repository.get_version(str(result.version_id))

    assert version.status == result.status == "failed"
    assert version.page_count == 1
    assert repository.get_source_anchors(version.id) == []


def test_pdf_is_unique_per_seminar(upload_setup, session, tmp_path):
    document_component, seminar_id = upload_setup
    other_id = SeminarRepository(session).create("Datenbanken", "WS 2026/27").id
    session.commit()

    document_component.upload(seminar_id, BytesIO(PDF), "rag.pdf")
    with pytest.raises(DuplicatePDF):
        document_component.upload(seminar_id, BytesIO(PDF), "kopie.pdf")

    document_component.upload(seminar_id, BytesIO(PDF + b"\n"), "rag.pdf")
    document_component.upload(other_id, BytesIO(PDF), "rag.pdf")
    assert len(DocumentRepository(session).get_by_seminar(seminar_id)) == 2
    assert len(list(tmp_path.rglob("*.pdf"))) == 3


def test_upload_rollback(upload_setup, session, tmp_path):
    document_component, seminar_id = upload_setup

    @event.listens_for(document_component.session_factory, "before_commit")
    def reject_commit(_):
        assert list(tmp_path.rglob("*.pdf"))
        raise IntegrityError(None, None, Exception("upload failed"))

    with pytest.raises(IntegrityError, match="upload failed"):
        document_component.upload(seminar_id, BytesIO(PDF), "rag.pdf")

    assert DocumentRepository(session).get_by_seminar(seminar_id) == []
    assert not list(tmp_path.rglob("*.pdf"))


def test_document_versions(upload_setup):
    document_component, seminar_id = upload_setup
    first = document_component.upload(seminar_id, BytesIO(PDF), "rag.pdf")
    document_id = str(first.document_id)
    second = document_component.upload_version(document_id, BytesIO(PDF + b"\n"), "v2.pdf")

    versions = document_component.get_versions(document_id)
    assert [v.id for v in versions] == [second.version_id, first.version_id]
    assert [v.version_number for v in versions] == [2, 1]

    path, filename = document_component.download(document_id)
    assert filename == "v2.pdf"
    assert path.read_bytes() == PDF + b"\n"

    path, filename = document_component.download(document_id, str(first.version_id))
    assert filename == "rag.pdf"
    assert path.read_bytes() == PDF


def test_download_rejects_version_of_another_document(upload_setup):
    document_component, seminar_id = upload_setup
    first = document_component.upload(seminar_id, BytesIO(PDF), "rag.pdf")
    other = document_component.upload(seminar_id, BytesIO(PDF + b"\n"), "other.pdf")

    with pytest.raises(DocumentNotFound):
        document_component.download(str(first.document_id), str(other.version_id))


def test_delete_document(upload_setup, session, tmp_path):
    document_component, seminar_id = upload_setup
    result = document_component.upload(seminar_id, BytesIO(PDF), "rag.pdf")
    document_id, version_id = str(result.document_id), str(result.version_id)

    document_component.delete(document_id)

    document_repository = DocumentRepository(session)
    assert document_repository.get_by_id(document_id) is None
    assert document_repository.get_version(version_id) is None
    assert document_repository.get_source_anchors(version_id) == []
    assert not (tmp_path / seminar_id / document_id).exists()
