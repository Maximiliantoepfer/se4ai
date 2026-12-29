from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base, new_id, utc_now
from .assessment_item import AssessmentItem


class Assessment(Base):
    __tablename__ = "assessments"
    __table_args__ = (CheckConstraint("status IN ('draft', 'submitted', 'completed')"),)

    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    document_version_id: Mapped[str] = mapped_column(
        ForeignKey("document_versions.id", ondelete="RESTRICT"), index=True
    )
    catalog_id: Mapped[str] = mapped_column(ForeignKey("evaluation_catalogs.id", ondelete="RESTRICT"))
    status: Mapped[str] = mapped_column(server_default="draft")
    ai_provider: Mapped[str | None]
    ai_model: Mapped[str | None]
    prompt_version: Mapped[str | None]
    created_at: Mapped[str] = mapped_column(default=utc_now)
    submitted_at: Mapped[str | None]
    completed_at: Mapped[str | None]
    finalized_at: Mapped[str | None]
    items: Mapped[list[AssessmentItem]] = relationship(passive_deletes="all")
