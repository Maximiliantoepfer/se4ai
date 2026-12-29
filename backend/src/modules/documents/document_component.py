import logging
from hashlib import sha256
from pathlib import Path, PureWindowsPath
from typing import BinaryIO

from pydantic import MISSING
from sqlalchemy.orm import sessionmaker

from ...core.exceptions import RandnotizError
from ...infrastructure.database.database import new_id
from ...infrastructure.database.models import SourceAnchor
from ...infrastructure.database.repositories.document_repository import DocumentRepository
from ...infrastructure.database.repositories.grading_repository import GradingRepository
from ...infrastructure.database.repositories.seminar_repository import SeminarRepository
from ...infrastructure.objectstore.object_store import ObjectStore
from ..rag.rag_component import RAGComponent
from .anonymizer import Anonymizer
from .pdf_parser import TextBlock, parse_pdf
from .schemas import (
    AnonymizedBlock,
    DocumentDetailResponse,
    DocumentResponse,
    DocumentSearchResult,
    DocumentUpdateRequest,
    DocumentUploadResponse,
    DocumentVersionResponse,
    SourceAnchorResponse,
)

MAX_PDF_SIZE = 20 * 1024 * 1024


class DocumentTooLarge(RandnotizError):
    pass


class InvalidPDF(RandnotizError):
    pass


class SeminarNotFound(RandnotizError):
    pass


class DocumentNotFound(RandnotizError):
    pass


class VersionUnavailable(RandnotizError):
    pass


class AssessmentExists(RandnotizError):
    pass


class IndexNotReady(RandnotizError):
    pass


class DocumentComponent:
    def __init__(
        self,
        session_factory: sessionmaker,
        object_store: ObjectStore,
        anonymizer: Anonymizer,
        rag_component: RAGComponent,
    ):
        self.session_factory = session_factory
        self.object_store = object_store
        self.anonymizer = anonymizer
        self.rag_component = rag_component

    def get_by_seminar(self, seminar_id: str) -> list[DocumentResponse]:
        with self.session_factory() as session:
            if SeminarRepository(session).get_by_id(seminar_id) is None:
                raise SeminarNotFound

            documents = DocumentRepository(session).get_by_seminar(seminar_id)
            return [DocumentResponse.model_validate(document) for document in documents]

    def get_by_id(self, document_id: str) -> DocumentDetailResponse:
        with self.session_factory() as session:
            document = DocumentRepository(session).get_by_id(document_id)
            if document is None:
                raise DocumentNotFound
            return DocumentDetailResponse.model_validate(document)

    def update(self, document_id: str, data: DocumentUpdateRequest) -> DocumentDetailResponse:
        version_files = {}
        with self.session_factory.begin() as session:
            repository = DocumentRepository(session)
            document = repository.get_by_id(document_id)
            if document is None:
                raise DocumentNotFound

            if data.active_version_id is not MISSING:
                version = repository.get_version(str(data.active_version_id))
                if version is None or version.document_id != document_id:
                    raise DocumentNotFound
                if version.status != "ready":
                    raise VersionUnavailable
                repository.set_active_version(version)
            if data.title is not MISSING:
                document.title = data.title
            if data.student_name is not MISSING and data.student_name != document.student_name:
                document.student_name = data.student_name
                if data.student_name is not None:
                    version_files = repository.start_reprocessing(document_id)
            session.flush()
            result = DocumentDetailResponse.model_validate(document)

        for version_id, key in version_files.items():
            try:
                self._process_pdf(version_id, self.object_store.get_path(key))
            except Exception as exc:
                logging.warning("Reprocessing version %s failed: %s", version_id, type(exc).__name__)
        return result

    def get_versions(self, document_id: str) -> list[DocumentVersionResponse]:
        with self.session_factory() as session:
            document_repository = DocumentRepository(session)
            if document_repository.get_by_id(document_id) is None:
                raise DocumentNotFound

            versions = document_repository.get_versions(document_id)
            return [DocumentVersionResponse.model_validate(version) for version in versions]

    def get_anonymized_blocks(self, document_id: str, version_id: str) -> list[AnonymizedBlock]:
        with self.session_factory() as session:
            repository = DocumentRepository(session)
            version = repository.get_version(version_id)
            if version is None or version.document_id != document_id:
                raise DocumentNotFound
            if version.status != "ready":
                raise VersionUnavailable
            try:
                blocks = self.object_store.load_anonymized(version.storage_key)
            except FileNotFoundError as exc:
                raise VersionUnavailable from exc
            anchors = repository.get_source_anchors(version_id)
            if not blocks or [b["source_anchor_id"] for b in blocks] != [a.id for a in anchors]:
                raise VersionUnavailable
            return [
                AnonymizedBlock(text=block["text"], source_anchor=anchor)
                for block, anchor in zip(blocks, anchors, strict=True)
            ]

    def search(
        self, document_id: str, version_id: str, query: str, limit: int
    ) -> list[DocumentSearchResult]:
        with self.session_factory() as session:
            repository = DocumentRepository(session)
            version = repository.get_version(version_id)
            if version is None or version.document_id != document_id:
                raise DocumentNotFound
            if version.status != "ready" or version.index_status != "indexed":
                raise IndexNotReady
            seminar_id = version.seminar_id
            student_name = repository.get_student_name(version_id)

        query = self.anonymizer.anonymize(query, student_name)
        hits = self.rag_component.retrieve(seminar_id, document_id, version_id, query, limit)
        if not hits or any(not hit.get("source_anchor_ids") for hit in hits):
            raise IndexNotReady

        anchor_ids = {anchor_id for hit in hits for anchor_id in hit["source_anchor_ids"]}
        with self.session_factory() as session:
            anchors = DocumentRepository(session).get_source_anchors(version_id, anchor_ids)
            sources = {a.id: SourceAnchorResponse.model_validate(a) for a in anchors}
        if sources.keys() != anchor_ids:
            raise IndexNotReady

        return [
            DocumentSearchResult(
                chunk_index=hit["chunk_index"],
                text=hit["text"],
                score=hit["score"],
                source_anchors=[sources[anchor_id] for anchor_id in hit["source_anchor_ids"]],
            )
            for hit in hits
        ]

    def download(self, document_id: str, version_id: str | None = None) -> tuple[Path, str]:
        with self.session_factory() as session:
            repository = DocumentRepository(session)
            if version_id is None:
                version = repository.get_active_version(document_id)
                if version is None and repository.get_by_id(document_id) is not None:
                    raise VersionUnavailable
            else:
                version = repository.get_version(version_id)
            if version is None or version.document_id != document_id:
                raise DocumentNotFound

            path = self.object_store.get_path(version.storage_key)
            if not path.is_file():
                raise DocumentNotFound
            return path, version.original_filename

    def delete(self, document_id: str) -> None:
        with self.session_factory() as session:
            repository = DocumentRepository(session)
            document = repository.get_for_deletion(document_id)
            if document is None:
                raise DocumentNotFound
            if GradingRepository(session).has_assessments(document_id):
                raise AssessmentExists

            with self.object_store.delete_document(document.seminar_id, document_id):
                self.rag_component.delete_document(document_id)
                repository.delete(document)
                session.commit()

    def delete_version(self, document_id: str, version_id: str) -> None:
        with self.session_factory() as session:
            repository = DocumentRepository(session)
            document = repository.get_for_deletion(document_id)
            version = repository.get_version(version_id)
            if document is None or version is None or version.document_id != document_id:
                raise DocumentNotFound
            if GradingRepository(session).has_assessments(document_id, version_id):
                raise AssessmentExists
            if (
                document.active_version_id == version_id
                or version.status == "processing"
                or version.index_status == "indexing"
                or not repository.has_other_version(version)
            ):
                raise VersionUnavailable

            with self.object_store.delete_version(version.seminar_id, document_id, version_id):
                self.rag_component.delete_version(version_id)
                try:
                    repository.delete_version(version)
                    session.commit()
                except Exception:
                    # The files can be restored, but the vectors are already gone.
                    session.rollback()
                    repository.update_index_status(version_id, "not_indexed")
                    session.commit()
                    raise

    def upload(
        self,
        seminar_id: str,
        file: BinaryIO,
        filename: str,
        title: str | None = None,
        student_name: str | None = None,
    ) -> DocumentUploadResponse:
        return self._upload(
            file, filename, seminar_id=seminar_id, title=title, student_name=student_name
        )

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
        student_name: str | None = None,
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
                    student_name = (student_name or "").strip() or None
                    document = document_repository.create(seminar_id, title, student_name)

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

        return self._process_pdf(version_id, self.object_store.get_path(key), activate_on_success=True)

    def _anonymize(
        self, version_id: str, pages: list[list[TextBlock]], student_name: str | None
    ) -> tuple[list[SourceAnchor], list[dict]]:
        anchors = []
        blocks = []
        for page_number, page in enumerate(pages, start=1):
            for paragraph_number, block in enumerate(page, start=1):
                anchor = SourceAnchor(
                    id=new_id(),
                    document_version_id=version_id,
                    page_number=page_number,
                    paragraph_number=paragraph_number,
                    bounding_boxes=[block.bounding_box],
                )
                anchors.append(anchor)
                blocks.append(
                    {
                        "source_anchor_id": anchor.id,
                        "page_number": page_number,
                        "paragraph_number": paragraph_number,
                        "kind": block.kind,
                        "text": self.anonymizer.anonymize(block.text, student_name),
                    }
                )
        return anchors, blocks

    def _process_pdf(
        self, version_id: str, path: Path, *, activate_on_success: bool = False
    ) -> DocumentUploadResponse:
        with self.session_factory() as session:
            document_repository = DocumentRepository(session)
            try:
                pages = parse_pdf(path)
                student_name = document_repository.get_student_name(version_id)
                anchors, blocks = self._anonymize(version_id, pages, student_name)
                if anchors:
                    document_repository.replace_source_anchors(version_id, anchors)

                status = "ready" if anchors else "failed"
                version = document_repository.update_version_status(
                    version_id, status, len(pages) or None
                )
                if activate_on_success and status == "ready":
                    document_repository.set_active_version(version)
                if blocks and self.rag_component.can_index:
                    document_repository.update_index_status(version_id, "indexing")
                seminar_id, document_id = version.seminar_id, version.document_id
                response = DocumentUploadResponse(
                    document_id=document_id,
                    version_id=version.id,
                    version_number=version.version_number,
                    status=version.status,
                    index_status=version.index_status,
                )
                if blocks:
                    with self.object_store.save_anonymized(path, blocks):
                        session.commit()
                else:
                    session.commit()
            except Exception:
                session.rollback()
                document_repository.update_version_status(version_id, "failed")
                session.commit()
                raise

        if response.index_status == "indexing":
            response.index_status = self._index_version(seminar_id, document_id, version_id, blocks)
        return response

    def _index_version(
        self, seminar_id: str, document_id: str, version_id: str, blocks: list[dict]
    ) -> str:
        try:
            indexed = self.rag_component.index_version(seminar_id, document_id, version_id, blocks)
            status = "indexed" if indexed else "not_indexed"
        except Exception as exc:
            logging.warning("Indexing version %s failed: %s", version_id, type(exc).__name__)
            status = "failed"

        with self.session_factory.begin() as session:
            DocumentRepository(session).update_index_status(version_id, status)
        return status
