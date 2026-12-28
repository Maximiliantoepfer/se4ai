from hashlib import sha256
from pathlib import Path, PureWindowsPath
from typing import BinaryIO

from sqlalchemy.orm import sessionmaker

from ...core.exceptions import RandnotizError
from ...infrastructure.database.database import new_id
from ...infrastructure.database.repositories.document_repository import DocumentRepository
from ...infrastructure.database.repositories.seminar_repository import SeminarRepository
from ...infrastructure.objectstore.object_store import ObjectStore
from .schemas import DocumentResponse, DocumentUploadResponse

MAX_PDF_SIZE = 20 * 1024 * 1024


class DocumentTooLarge(RandnotizError):
    pass


class InvalidPDF(RandnotizError):
    pass


class SeminarNotFound(RandnotizError):
    pass


class DocumentNotFound(RandnotizError):
    pass


class DocumentComponent:
    def __init__(self, session_factory: sessionmaker, object_store: ObjectStore):
        self.session_factory = session_factory
        self.object_store = object_store

    def get_by_seminar(self, seminar_id: str) -> list[DocumentResponse]:
        with self.session_factory() as session:
            if SeminarRepository(session).get_by_id(seminar_id) is None:
                raise SeminarNotFound

            documents = DocumentRepository(session).get_by_seminar(seminar_id)
            return [DocumentResponse.model_validate(document) for document in documents]

    def download(self, document_id: str) -> tuple[Path, str]:
        with self.session_factory() as session:
            version = DocumentRepository(session).get_latest_version(document_id)
            if version is None:
                raise DocumentNotFound

            path = self.object_store.get_path(version.storage_key)
            if not path.is_file():
                raise DocumentNotFound
            return path, version.original_filename

    def delete(self, document_id: str) -> None:
        with self.session_factory() as session:
            document_repository = DocumentRepository(session)
            document = document_repository.get_by_id(document_id)
            if document is None:
                raise DocumentNotFound

            with self.object_store.delete_document(document.seminar_id, document.id):
                document_repository.delete(document)
                session.commit()

    def upload(
        self, seminar_id: str, file: BinaryIO, filename: str, title: str | None = None
    ) -> DocumentUploadResponse:
        content = file.read(MAX_PDF_SIZE + 1)
        if len(content) > MAX_PDF_SIZE:
            raise DocumentTooLarge
        if not content.startswith(b"%PDF-"):
            raise InvalidPDF

        original = PureWindowsPath(filename)
        title = (title or "").strip() or original.stem
        file_hash = sha256(content).hexdigest()
        key = None
        try:
            with self.session_factory.begin() as session:
                if SeminarRepository(session).get_by_id(seminar_id) is None:
                    raise SeminarNotFound

                document_repository = DocumentRepository(session)
                document = document_repository.create(seminar_id, title)
                version_id = new_id()
                version = document_repository.create_version(
                    document,
                    version_id=version_id,
                    original_filename=original.name,
                    storage_key=f"{seminar_id}/{document.id}/{version_id}/original.pdf",
                    file_size=len(content),
                    file_hash=file_hash,
                )
                key = version.storage_key
                self.object_store.save(key, content)
                return DocumentUploadResponse(
                    document_id=document.id,
                    version_id=version.id,
                    version_number=version.version_number,
                    status=version.status,
                )
        except Exception:
            if key is not None:
                self.object_store.delete(key)
            raise
