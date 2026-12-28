from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base, new_id, utc_now


class DocumentVersion(Base):
    __tablename__ = "document_versions"
    __table_args__ = (
        UniqueConstraint("document_id", "version_number"),
        CheckConstraint("status IN ('uploaded', 'processing', 'ready', 'failed')"),
    )

    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"))
    version_number: Mapped[int]
    original_filename: Mapped[str]
    storage_key: Mapped[str]
    file_size: Mapped[int]
    file_hash: Mapped[str]
    page_count: Mapped[int | None]
    status: Mapped[str] = mapped_column(default="uploaded")
    created_at: Mapped[str] = mapped_column(default=utc_now)
