from sqlalchemy import delete, select, update
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

from ....core.exceptions import DuplicatePDF
from ..database import new_id
from ..models import Document, DocumentVersion, SourceAnchor


class DocumentRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, seminar_id: str, title: str, student_name: str | None = None) -> Document:
        document = Document(seminar_id=seminar_id, title=title, student_name=student_name)
        self.session.add(document)
        self.session.flush()
        return document

    def get_by_id(self, document_id: str) -> Document | None:
        return self.session.get(Document, document_id)

    def delete(self, document: Document) -> None:
        self.session.delete(document)

    def get_by_seminar(self, seminar_id: str) -> list[Document]:
        query = select(Document).where(Document.seminar_id == seminar_id)
        return list(self.session.scalars(query.order_by(Document.title)))

    def create_version(
        self,
        document: Document,
        *,
        original_filename: str,
        storage_key: str,
        file_size: int,
        file_hash: str,
        version_id: str | None = None,
    ) -> DocumentVersion:
        next_number = self.session.scalar(
            update(Document)
            .where(Document.id == document.id)
            .values(last_version_number=Document.last_version_number + 1)
            .returning(Document.last_version_number)
        )
        statement = (
            insert(DocumentVersion)
            .values(
                id=version_id or new_id(),
                seminar_id=document.seminar_id,
                document_id=document.id,
                version_number=next_number,
                original_filename=original_filename,
                storage_key=storage_key,
                file_size=file_size,
                file_hash=file_hash,
            )
            .on_conflict_do_nothing(index_elements=["seminar_id", "file_hash"])
            .returning(DocumentVersion)
        )
        version = self.session.scalar(statement)
        if version is None:
            raise DuplicatePDF
        return version

    def get_version(self, version_id: str) -> DocumentVersion | None:
        return self.session.get(DocumentVersion, version_id)

    def get_version_for_deletion(self, version_id: str) -> DocumentVersion | None:
        # Prevent concurrent activation or deletion between the checks and the commit.
        self.session.connection().exec_driver_sql("BEGIN IMMEDIATE")
        return self.get_version(version_id)

    def delete_version(self, version: DocumentVersion) -> None:
        self.session.delete(version)

    def has_other_version(self, version: DocumentVersion) -> bool:
        query = select(DocumentVersion.id).where(
            DocumentVersion.document_id == version.document_id, DocumentVersion.id != version.id
        )
        return self.session.scalar(query.limit(1)) is not None

    def get_student_name(self, version_id: str) -> str | None:
        query = (
            select(Document.student_name)
            .join(DocumentVersion, DocumentVersion.document_id == Document.id)
            .where(DocumentVersion.id == version_id)
        )
        return self.session.scalar(query)

    def get_versions(self, document_id: str) -> list[DocumentVersion]:
        query = (
            select(DocumentVersion)
            .where(DocumentVersion.document_id == document_id)
            .order_by(DocumentVersion.version_number.desc())
        )
        return list(self.session.scalars(query))

    def get_active_version(self, document_id: str) -> DocumentVersion | None:
        query = (
            select(DocumentVersion)
            .join(Document, Document.active_version_id == DocumentVersion.id)
            .where(Document.id == document_id)
        )
        return self.session.scalar(query)

    def set_active_version(self, version: DocumentVersion) -> None:
        self.session.get_one(Document, version.document_id).active_version_id = version.id

    def update_version_status(
        self, version_id: str, status: str, page_count: int | None = None
    ) -> DocumentVersion:
        version = self.session.get_one(DocumentVersion, version_id)
        version.status = status
        if status == "processing":
            version.index_status = "not_indexed"
        if page_count is not None:
            version.page_count = page_count
        self.session.flush()
        return version

    def update_index_status(self, version_id: str, status: str) -> None:
        self.session.get_one(DocumentVersion, version_id).index_status = status

    def start_reprocessing(self, document_id: str) -> dict[str, str]:
        statement = (
            update(DocumentVersion)
            .where(DocumentVersion.document_id == document_id)
            .values(status="processing", index_status="not_indexed")
            .returning(DocumentVersion.id, DocumentVersion.storage_key)
        )
        return dict(self.session.execute(statement).all())

    def create_source_anchors(self, anchors: list[SourceAnchor]) -> None:
        self.session.add_all(anchors)
        self.session.flush()

    def replace_source_anchors(self, version_id: str, anchors: list[SourceAnchor]) -> None:
        self.session.execute(delete(SourceAnchor).where(SourceAnchor.document_version_id == version_id))
        self.create_source_anchors(anchors)

    def get_source_anchors(
        self, version_id: str, anchor_ids: set[str] | None = None
    ) -> list[SourceAnchor]:
        query = (
            select(SourceAnchor)
            .where(SourceAnchor.document_version_id == version_id)
            .order_by(SourceAnchor.page_number, SourceAnchor.paragraph_number)
        )
        if anchor_ids is not None:
            query = query.where(SourceAnchor.id.in_(anchor_ids))
        return list(self.session.scalars(query))
