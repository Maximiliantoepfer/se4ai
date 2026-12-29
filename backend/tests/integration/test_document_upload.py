import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from src.api.v1.document_controller import router
from src.core.exceptions import DuplicatePDF
from src.infrastructure.database.repositories.document_repository import DocumentRepository
from src.infrastructure.database.repositories.grading_repository import GradingRepository
from src.infrastructure.database.repositories.seminar_repository import SeminarRepository
from src.infrastructure.llm.llm_component import LLMComponent
from src.infrastructure.objectstore.object_store import ObjectStore
from src.modules.documents.document_component import (
    DocumentComponent,
    DocumentNotFound,
    IndexNotReady,
    VersionUnavailable,
)
from src.modules.documents.schemas import DocumentUpdateRequest
from src.modules.rag.rag_component import RAGComponent
from src.modules.seminars.catalog_parser import load_default_catalog

FIXTURES = Path(__file__).parents[1] / "fixtures"
PDF = (FIXTURES / "text.pdf").read_bytes()


@pytest.fixture
def llm():
    client = Mock(spec=LLMComponent, can_embed=True)
    client.embed.side_effect = lambda texts: [[1.0, 0.0] for _ in texts]
    return client


@pytest.fixture
def upload_setup(session, tmp_path, anonymizer, llm, store):
    seminar_id = SeminarRepository(session).create("SE4AI", "WS 2026/27").id
    session.commit()
    document_component = DocumentComponent(
        sessionmaker(session.get_bind()), ObjectStore(tmp_path), anonymizer, RAGComponent(llm, store)
    )
    return document_component, seminar_id


def test_upload_document(upload_setup, session, tmp_path, llm):
    document_component, seminar_id = upload_setup
    llm.can_embed = False
    result = document_component.upload(seminar_id, BytesIO(PDF), "rag.pdf")

    document_repository = DocumentRepository(session)
    document = document_repository.get_by_id(str(result.document_id))
    version = document_repository.get_version(str(result.version_id))
    assert document.seminar_id == seminar_id
    assert document.title == "rag"
    assert document.active_version_id == version.id
    assert version.document_id == document.id
    assert version.version_number == result.version_number == 1
    assert version.status == result.status == "ready"
    assert version.index_status == result.index_status == "not_indexed"
    llm.embed.assert_not_called()
    assert version.original_filename == "rag.pdf"
    assert version.file_size == len(PDF)
    assert version.file_hash == sha256(PDF).hexdigest()
    assert version.storage_key == f"{document.seminar_id}/{document.id}/{version.id}/original.pdf"
    original = tmp_path / version.storage_key
    assert original.read_bytes() == PDF
    blocks = json.loads(original.with_name("anonymized.json").read_text(encoding="utf-8"))
    loaded = document_component.get_anonymized_blocks(document.id, version.id)
    assert [b.text for b in loaded] == [b["text"] for b in blocks]
    assert [str(b.source_anchor.id) for b in loaded] == [b["source_anchor_id"] for b in blocks]
    assert blocks[0] == {
        "source_anchor_id": document_repository.get_source_anchors(version.id)[0].id,
        "page_number": 1,
        "paragraph_number": 1,
        "kind": "heading",
        "text": "Grundlagen",
    }


def test_document_metadata(upload_setup, llm):
    documents, seminar_id = upload_setup
    result = documents.upload(seminar_id, BytesIO(PDF), "rag.pdf", student_name="Grundlagen")
    path = documents.download(str(result.document_id))[0].with_name("anonymized.json")
    original = path.read_bytes()
    llm.embed.reset_mock()

    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    app.state.document_component = documents
    url = f"/api/v1/documents/{result.document_id}"
    with TestClient(app) as client:
        assert client.get(url).json()["title"] == "rag"
        assert client.patch(url, json={"title": " "}).status_code == 422
        assert client.patch(url, json={"title": " Neu "}).json()["student_name"] == "Grundlagen"
        assert client.patch(url, json={"student_name": None}).status_code == 200
        details = client.get(url).json()
        assert details["title"] == "Neu"
        assert details["student_name"] is None
    assert path.read_bytes() == original
    llm.embed.assert_not_called()


def test_name_correction_reindexes_all_versions(upload_setup):
    documents, seminar_id = upload_setup
    first = documents.upload(seminar_id, BytesIO(PDF), "rag.pdf", student_name="Grundlage")
    document_id = str(first.document_id)
    second = documents.upload_version(document_id, BytesIO(PDF + b"\n"), "v2.pdf")

    documents.update(document_id, DocumentUpdateRequest(active_version_id=first.version_id))
    documents.update(document_id, DocumentUpdateRequest(student_name="Grundlagen"))
    assert documents.get_by_id(document_id).active_version_id == first.version_id

    for version in (first, second):
        hits = documents.search(document_id, str(version.version_id), "Fazit", 5)
        assert any("<STUDENT>" in hit.text for hit in hits)


def test_name_correction_continues_after_missing_pdf(upload_setup):
    documents, seminar_id = upload_setup
    first = documents.upload(seminar_id, BytesIO(PDF), "rag.pdf")
    document_id = str(first.document_id)
    second = documents.upload_version(document_id, BytesIO(PDF + b"\n"), "v2.pdf")
    documents.download(document_id, str(first.version_id))[0].unlink()

    documents.update(document_id, DocumentUpdateRequest(student_name="Grundlagen"))

    versions = {v.id: v for v in documents.get_versions(document_id)}
    assert versions[first.version_id].status == "failed"
    hits = documents.search(document_id, str(second.version_id), "Fazit", 5)
    assert any("<STUDENT>" in hit.text for hit in hits)


def test_pdf_source_anchors(upload_setup, session):
    document_component, seminar_id = upload_setup
    result = document_component.upload(seminar_id, BytesIO(PDF), "rag.pdf")
    repository = DocumentRepository(session)
    version_id = str(result.version_id)
    anchors = repository.get_source_anchors(version_id)

    assert repository.get_version(version_id).page_count == 2
    assert [(a.page_number, a.paragraph_number) for a in anchors] == [(1, 1), (1, 2), (2, 1)]
    assert anchors[0].bounding_boxes[0] == pytest.approx([30, 37.312, 119.792, 53.312])


def test_search_version(upload_setup, session, llm):
    documents, seminar_id = upload_setup
    result = documents.upload(seminar_id, BytesIO(PDF), "rag.pdf", student_name="Max Muster")
    document_id, version_id = str(result.document_id), str(result.version_id)
    repository = DocumentRepository(session)

    hits = documents.search(document_id, version_id, "Max Muster", 5)
    llm.embed.assert_called_with(["<STUDENT>"])
    ids = [a.id for a in repository.get_source_anchors(version_id)]
    assert {hit.chunk_index: [str(a.id) for a in hit.source_anchors] for hit in hits} == {
        0: ids[:2],
        1: ids[2:],
    }

    repository.update_index_status(version_id, "not_indexed")
    session.commit()
    with pytest.raises(IndexNotReady):
        documents.search(document_id, version_id, "Fazit", 5)


def test_reprocess_version(upload_setup, session, tmp_path, store):
    document_component, seminar_id = upload_setup
    first = document_component.upload(seminar_id, BytesIO(PDF), "rag.pdf", student_name="Grundlagen")
    document_id, version_id = str(first.document_id), str(first.version_id)
    second = document_component.upload_version(document_id, BytesIO(PDF + b"\n"), "v2.pdf")
    assert first.index_status == second.index_status == "indexed"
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
    assert document_component.get_by_id(document_id).active_version_id == second.version_id
    anchors = repository.get_source_anchors(version_id)
    assert len(anchors) == 3
    assert path.read_bytes() != previous
    assert [b["source_anchor_id"] for b in json.loads(path.read_bytes())] == [a.id for a in anchors]
    assert other.read_bytes() == unchanged
    other_anchors = repository.get_source_anchors(str(second.version_id))
    assert len(other_anchors) == 3
    name = store.client.get_collections().collections[0].name
    points, _ = store.client.scroll(name)
    assert {p.payload["version_id"] for p in points} == {version_id, str(second.version_id)}
    assert {a for p in points for a in p.payload["source_anchor_ids"]} == {
        a.id for a in anchors + other_anchors
    }


def test_index_failure_keeps_pdf(upload_setup, llm):
    document_component, seminar_id = upload_setup
    llm.embed.side_effect = RuntimeError("Provider unavailable")
    result = document_component.upload(seminar_id, BytesIO(PDF), "rag.pdf")
    document_id = str(result.document_id)
    version = document_component.get_versions(document_id)[0]
    assert version.status == result.status == "ready"
    assert version.index_status == result.index_status == "failed"
    assert document_component.download(document_id)[0].read_bytes() == PDF


def test_pdf_without_text(upload_setup, session):
    document_component, seminar_id = upload_setup
    with (FIXTURES / "no_text.pdf").open("rb") as file:
        result = document_component.upload(seminar_id, file, "no_text.pdf")
    repository = DocumentRepository(session)
    version = repository.get_version(str(result.version_id))

    assert version.status == result.status == "failed"
    assert version.page_count == 1
    assert repository.get_source_anchors(version.id) == []
    document_id = str(result.document_id)
    assert document_component.get_by_id(document_id).active_version_id is None
    with pytest.raises(VersionUnavailable):
        document_component.download(document_id)
    update = DocumentUpdateRequest(active_version_id=result.version_id)
    with pytest.raises(VersionUnavailable):
        document_component.update(document_id, update)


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


def test_document_versions(upload_setup, llm):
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

    llm.embed.reset_mock()
    for version, filename in ((first, "rag.pdf"), (second, "v2.pdf")):
        update = DocumentUpdateRequest(active_version_id=version.version_id)
        assert document_component.update(document_id, update).active_version_id == version.version_id
        assert document_component.download(document_id)[1] == filename
    llm.embed.assert_not_called()

    with (FIXTURES / "no_text.pdf").open("rb") as file:
        failed = document_component.upload_version(document_id, file, "v3.pdf")
    assert failed.status == "failed"
    assert document_component.get_by_id(document_id).active_version_id == second.version_id


def test_rejects_version_of_another_document(upload_setup):
    document_component, seminar_id = upload_setup
    first = document_component.upload(seminar_id, BytesIO(PDF), "rag.pdf")
    other = document_component.upload(seminar_id, BytesIO(PDF + b"\n"), "other.pdf")

    with pytest.raises(DocumentNotFound):
        document_component.download(str(first.document_id), str(other.version_id))
    update = DocumentUpdateRequest(active_version_id=other.version_id)
    with pytest.raises(DocumentNotFound):
        document_component.update(str(first.document_id), update)


def test_delete_version(upload_setup, session, store):
    documents, seminar_id = upload_setup
    first = documents.upload(seminar_id, BytesIO(PDF), "v1.pdf")
    document_id = str(first.document_id)
    second = documents.upload_version(document_id, BytesIO(PDF + b"\n"), "v2.pdf")
    version_id = str(second.version_id)
    folder = documents.download(document_id)[0].parent
    documents.update(document_id, DocumentUpdateRequest(active_version_id=first.version_id))

    documents.delete_version(document_id, version_id)

    repository = DocumentRepository(session)
    assert not folder.exists()
    assert repository.get_version(version_id) is None
    assert repository.get_source_anchors(version_id) == []
    assert not store.search(seminar_id, document_id, version_id, [1.0, 0.0], 5)
    assert documents.download(document_id)[0].read_bytes() == PDF
    assert documents.search(document_id, str(first.version_id), "Fazit", 5)
    assert documents.upload_version(document_id, BytesIO(PDF + b"\n"), "v3.pdf").version_number == 3


def test_delete_version_rejects_protected_or_foreign_versions(upload_setup):
    documents, seminar_id = upload_setup
    first = documents.upload(seminar_id, BytesIO(PDF), "v1.pdf")
    document_id = str(first.document_id)
    active = documents.upload_version(document_id, BytesIO(PDF + b"\n"), "v2.pdf")
    with (FIXTURES / "no_text.pdf").open("rb") as file:
        only = documents.upload(seminar_id, file, "no_text.pdf")

    with pytest.raises(VersionUnavailable):
        documents.delete_version(document_id, str(active.version_id))
    with pytest.raises(VersionUnavailable):
        documents.delete_version(str(only.document_id), str(only.version_id))
    with pytest.raises(DocumentNotFound):
        documents.delete_version(document_id, str(only.version_id))


def test_assessment_protects_version_and_document(upload_setup, session):
    documents, seminar_id = upload_setup
    first = documents.upload(seminar_id, BytesIO(PDF), "v1.pdf")
    document_id, version_id = str(first.document_id), str(first.version_id)
    second = documents.upload_version(document_id, BytesIO(PDF + b"\n"), "v2.pdf")
    catalog = SeminarRepository(session).create_catalog(seminar_id, "A", load_default_catalog())
    version = DocumentRepository(session).get_version(version_id)
    GradingRepository(session).create(version, catalog)
    session.commit()

    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    app.state.document_component = documents
    url = f"/api/v1/documents/{document_id}"
    with TestClient(app) as client:
        assert client.delete(f"{url}/versions/{version_id}").status_code == 409
        assert client.delete(url).status_code == 409
        assert client.patch(url, json={"active_version_id": version_id}).status_code == 200
        assert client.delete(f"{url}/versions/{second.version_id}").status_code == 204
    assert [v.id for v in documents.get_versions(document_id)] == [first.version_id]
    assert documents.download(document_id, version_id)[0].read_bytes() == PDF
    assert documents.search(document_id, version_id, "Fazit", 5)


def test_delete_document(upload_setup, session, tmp_path, store):
    document_component, seminar_id = upload_setup
    result = document_component.upload(seminar_id, BytesIO(PDF), "rag.pdf")
    document_id, version_id = str(result.document_id), str(result.version_id)

    with patch.object(store, "delete_document", side_effect=RuntimeError("Qdrant unavailable")):
        with pytest.raises(RuntimeError, match="Qdrant unavailable"):
            document_component.delete(document_id)
    assert document_component.download(document_id)[0].read_bytes() == PDF

    document_component.delete(document_id)
    name = store.client.get_collections().collections[0].name
    assert store.client.count(name).count == 0

    document_repository = DocumentRepository(session)
    assert document_repository.get_by_id(document_id) is None
    assert document_repository.get_version(version_id) is None
    assert document_repository.get_source_anchors(version_id) == []
    assert not (tmp_path / seminar_id / document_id).exists()
