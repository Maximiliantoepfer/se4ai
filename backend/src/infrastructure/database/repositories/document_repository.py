from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import Document, DocumentVersion, SourceAnchor


class DocumentRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, seminar_id: str, title: str) -> Document:
        document = Document(seminar_id=seminar_id, title=title)
        self.session.add(document)
        self.session.flush()
        return document

    def get_by_id(self, document_id: str) -> Document | None:
        return self.session.get(Document, document_id)

    def get_by_seminar(self, seminar_id: str) -> list[Document]:
        query = select(Document).where(Document.seminar_id == seminar_id)
        return list(self.session.scalars(query.order_by(Document.title)))

    def create_version(
        self,
        document_id: str,
        *,
        original_filename: str,
        storage_key: str,
        file_size: int,
        file_hash: str,
        version_id: str | None = None,
    ) -> DocumentVersion:
        latest = self.get_latest_version(document_id)
        version = DocumentVersion(
            id=version_id,
            document_id=document_id,
            version_number=latest.version_number + 1 if latest else 1,
            original_filename=original_filename,
            storage_key=storage_key,
            file_size=file_size,
            file_hash=file_hash,
        )
        self.session.add(version)
        self.session.flush()
        return version

    def get_version(self, version_id: str) -> DocumentVersion | None:
        return self.session.get(DocumentVersion, version_id)

    def get_latest_version(self, document_id: str) -> DocumentVersion | None:
        query = (
            select(DocumentVersion)
            .where(DocumentVersion.document_id == document_id)
            .order_by(DocumentVersion.version_number.desc())
            .limit(1)
        )
        return self.session.scalar(query)

    def update_version_status(
        self, version_id: str, status: str, page_count: int | None = None
    ) -> None:
        version = self.session.get_one(DocumentVersion, version_id)
        version.status = status
        if page_count is not None:
            version.page_count = page_count
        self.session.flush()

    def create_source_anchors(self, anchors: list[SourceAnchor]) -> None:
        self.session.add_all(anchors)
        self.session.flush()

    def get_source_anchors(self, version_id: str) -> list[SourceAnchor]:
        query = (
            select(SourceAnchor)
            .where(SourceAnchor.document_version_id == version_id)
            .order_by(SourceAnchor.page_number, SourceAnchor.paragraph_number)
        )
        return list(self.session.scalars(query))
