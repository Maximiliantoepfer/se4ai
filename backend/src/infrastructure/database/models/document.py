from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base, new_id, utc_now


class Document(Base):
    __tablename__ = "documents"
    __table_args__ = (UniqueConstraint("seminar_id", "id"),)

    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    seminar_id: Mapped[str] = mapped_column(ForeignKey("seminars.id"))
    title: Mapped[str]
    student_name: Mapped[str | None]
    active_version_id: Mapped[str | None] = mapped_column(
        ForeignKey("document_versions.id", ondelete="SET NULL", use_alter=True)
    )
    last_version_number: Mapped[int] = mapped_column(server_default="0")
    created_at: Mapped[str] = mapped_column(default=utc_now)
    updated_at: Mapped[str] = mapped_column(default=utc_now, onupdate=utc_now)
