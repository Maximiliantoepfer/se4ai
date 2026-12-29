from sqlalchemy import JSON, CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base, new_id


class AssessmentItem(Base):
    __tablename__ = "assessment_items"
    __table_args__ = (
        UniqueConstraint("assessment_id", "criterion_id"),
        CheckConstraint("reviewer_points >= 0"),
        CheckConstraint("ai_points >= 0"),
        CheckConstraint("final_points >= 0"),
    )

    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    assessment_id: Mapped[str] = mapped_column(ForeignKey("assessments.id", ondelete="CASCADE"))
    criterion_id: Mapped[str] = mapped_column(ForeignKey("evaluation_criteria.id", ondelete="RESTRICT"))
    reviewer_points: Mapped[int | None]
    reviewer_comment: Mapped[str | None]
    ai_points: Mapped[int | None]
    ai_reasoning: Mapped[str | None]
    ai_sources: Mapped[list[dict] | None] = mapped_column(JSON)
    final_points: Mapped[int | None]
    final_comment: Mapped[str | None]
