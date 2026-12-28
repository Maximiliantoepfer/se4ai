from hashlib import sha256
from pathlib import Path, PureWindowsPath
from typing import BinaryIO

from sqlalchemy.orm import sessionmaker

from ...core.exceptions import RandnotizError
from ...infrastructure.database.database import new_id
from ...infrastructure.database.models import SourceAnchor
from ...infrastructure.database.repositories.document_repository import DocumentRepository
from ...infrastructure.database.repositories.seminar_repository import SeminarRepository
from ...infrastructure.objectstore.object_store import ObjectStore
from .anonymizer import Anonymizer
from .pdf_parser import parse_pdf
from .schemas import DocumentResponse, DocumentUploadResponse, DocumentVersionResponse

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
    def __init__(
        self, session_factory: sessionmaker, object_store: ObjectStore, anonymizer: Anonymizer
    ):
        self.session_factory = session_factory
        self.object_store = object_store
        self.anonymizer = anonymizer

    def get_by_seminar(self, seminar_id: str) -> list[DocumentResponse]:
        with self.session_factory() as session:
            if SeminarRepository(session).get_by_id(seminar_id) is None:
                raise SeminarNotFound

            documents = DocumentRepository(session).get_by_seminar(seminar_id)
            return [DocumentResponse.model_validate(document) for document in documents]

    def get_versions(self, document_id: str) -> list[DocumentVersionResponse]:
        with self.session_factory() as session:
            document_repository = DocumentRepository(session)
            if document_repository.get_by_id(document_id) is None:
                raise DocumentNotFound

            versions = document_repository.get_versions(document_id)
            return [DocumentVersionResponse.model_validate(version) for version in versions]

    def download(self, document_id: str, version_id: str | None = None) -> tuple[Path, str]:
        with self.session_factory() as session:
            document_repository = DocumentRepository(session)
            version = (
                document_repository.get_version(version_id)
                if version_id is not None
                else document_repository.get_latest_version(document_id)
            )
            if version is None or version.document_id != document_id:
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
        return self._upload(file, filename, seminar_id=seminar_id, title=title)

    def upload_version(
        self, document_id: str, file: BinaryIO, filename: str
    ) -> DocumentUploadResponse:
        return self._upload(file, filename, document_id=document_id)

    def process_version(self, document_id: str, version_id: str) -> DocumentUploadResponse:
        path, _ = self.download(document_id, version_id)
        with self.session_factory.begin() as session:
            DocumentRepository(session).update_version_status(version_id, "processing")
        return self._process_pdf(version_id, path)

    def _upload(
        self,
        file: BinaryIO,
        filename: str,
        *,
        seminar_id: str | None = None,
        title: str | None = None,
        document_id: str | None = None,
    ) -> DocumentUploadResponse:
        content = file.read(MAX_PDF_SIZE + 1)
        if len(content) > MAX_PDF_SIZE:
            raise DocumentTooLarge
        if not content.startswith(b"%PDF-"):
            raise InvalidPDF

        original = PureWindowsPath(filename)
        file_hash = sha256(content).hexdigest()
        key = None
        try:
            with self.session_factory.begin() as session:
                document_repository = DocumentRepository(session)
                if document_id is not None:
                    document = document_repository.get_by_id(document_id)
                    if document is None:
                        raise DocumentNotFound
                else:
                    if seminar_id is None or SeminarRepository(session).get_by_id(seminar_id) is None:
                        raise SeminarNotFound
                    title = (title or "").strip() or original.stem
                    document = document_repository.create(seminar_id, title)

                version_id = new_id()
                version = document_repository.create_version(
                    document,
                    version_id=version_id,
                    original_filename=original.name,
                    storage_key=f"{document.seminar_id}/{document.id}/{version_id}/original.pdf",
                    file_size=len(content),
                    file_hash=file_hash,
                )
                key = version.storage_key
                self.object_store.save(key, content)
                document_repository.update_version_status(version_id, "processing")
        except Exception:
            if key is not None:
                self.object_store.delete(key)
            raise

        return self._process_pdf(version_id, self.object_store.get_path(key))

    def _process_pdf(self, version_id: str, path: Path) -> DocumentUploadResponse:
        pages = parse_pdf(path)
        anchors = [
            SourceAnchor(
                document_version_id=version_id,
                page_number=page_number,
                paragraph_number=paragraph_number,
                bounding_boxes=[block.bounding_box],
            )
            for page_number, blocks in enumerate(pages, start=1)
            for paragraph_number, block in enumerate(blocks, start=1)
        ]
        for blocks in pages:
            for block in blocks:
                block.text = self.anonymizer.anonymize(block.text)

        status = "ready" if anchors else "failed"
        with self.session_factory.begin() as session:
            document_repository = DocumentRepository(session)
            if anchors:
                document_repository.replace_source_anchors(version_id, anchors)
            version = document_repository.update_version_status(version_id, status, len(pages) or None)
            return DocumentUploadResponse(
                document_id=version.document_id,
                version_id=version.id,
                version_number=version.version_number,
                status=version.status,
            )
