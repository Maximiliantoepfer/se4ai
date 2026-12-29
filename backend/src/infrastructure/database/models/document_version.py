from sqlalchemy import CheckConstraint, ForeignKeyConstraint, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base, new_id, utc_now


class DocumentVersion(Base):
    __tablename__ = "document_versions"
    __table_args__ = (
        ForeignKeyConstraint(
            ["seminar_id", "document_id"], ["documents.seminar_id", "documents.id"], ondelete="CASCADE"
        ),
        UniqueConstraint("seminar_id", "file_hash"),
        UniqueConstraint("document_id", "version_number"),
        CheckConstraint("status IN ('uploaded', 'processing', 'ready', 'failed')"),
        CheckConstraint("index_status IN ('not_indexed', 'indexing', 'indexed', 'failed')"),
    )

    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    seminar_id: Mapped[str]
    document_id: Mapped[str]
    version_number: Mapped[int]
    original_filename: Mapped[str]
    storage_key: Mapped[str]
    file_size: Mapped[int]
    file_hash: Mapped[str]
    page_count: Mapped[int | None]
    status: Mapped[str] = mapped_column(default="uploaded")
    index_status: Mapped[str] = mapped_column(default="not_indexed")
    created_at: Mapped[str] = mapped_column(default=utc_now)
