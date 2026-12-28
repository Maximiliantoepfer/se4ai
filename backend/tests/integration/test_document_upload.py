from hashlib import sha256
from io import BytesIO

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from src.infrastructure.database.repositories.document_repository import DocumentRepository
from src.infrastructure.database.repositories.seminar_repository import SeminarRepository
from src.infrastructure.objectstore.object_store import ObjectStore
from src.modules.documents.document_component import DocumentComponent

PDF = b"%PDF-1.7\n%%EOF"


@pytest.fixture
def upload_setup(session, tmp_path):
    seminar_id = SeminarRepository(session).create("SE4AI", "WS 2026/27").id
    session.commit()
    document_component = DocumentComponent(sessionmaker(session.get_bind()), ObjectStore(tmp_path))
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
    assert version.status == result.status == "uploaded"
    assert version.original_filename == "rag.pdf"
    assert version.file_size == len(PDF)
    assert version.file_hash == sha256(PDF).hexdigest()
    assert version.storage_key == f"{document.seminar_id}/{document.id}/{version.id}/original.pdf"
    assert (tmp_path / version.storage_key).read_bytes() == PDF


def test_upload_rollback(upload_setup, session, tmp_path):
    document_component, seminar_id = upload_setup
    session.execute(text("""
        CREATE TRIGGER reject_version BEFORE INSERT ON document_versions
        BEGIN SELECT RAISE(ABORT, 'upload failed'); END
    """))
    session.commit()

    with pytest.raises(IntegrityError, match="upload failed"):
        document_component.upload(seminar_id, BytesIO(PDF), "rag.pdf")

    assert DocumentRepository(session).get_by_seminar(seminar_id) == []
    assert not list(tmp_path.rglob("*.pdf"))
