from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base, utc_now


class ReviewReport(Base):
    __tablename__ = "review_reports"

    assessment_id: Mapped[str] = mapped_column(
        ForeignKey("assessments.id", ondelete="RESTRICT"), primary_key=True
    )
    sections: Mapped[list[dict]] = mapped_column(JSON)
    ai_provider: Mapped[str]
    ai_model: Mapped[str]
    prompt_version: Mapped[str]
    created_at: Mapped[str] = mapped_column(default=utc_now)
    finalized_at: Mapped[str | None]
