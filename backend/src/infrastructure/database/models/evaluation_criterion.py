from sqlalchemy import JSON, CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base, new_id


class EvaluationCriterion(Base):
    __tablename__ = "evaluation_criteria"
    __table_args__ = (
        UniqueConstraint("catalog_id", "position"),
        CheckConstraint("max_points > 0"),
    )

    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    catalog_id: Mapped[str] = mapped_column(ForeignKey("evaluation_catalogs.id", ondelete="CASCADE"))
    position: Mapped[int]
    name: Mapped[str]
    description: Mapped[str]
    max_points: Mapped[int]
    guidance: Mapped[str | None]
    additional_context: Mapped[dict | None] = mapped_column(JSON)
