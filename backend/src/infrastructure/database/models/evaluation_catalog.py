from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base, new_id, utc_now
from .evaluation_criterion import EvaluationCriterion


class EvaluationCatalog(Base):
    __tablename__ = "evaluation_catalogs"
    __table_args__ = (UniqueConstraint("seminar_id", "version_number"),)

    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    seminar_id: Mapped[str] = mapped_column(ForeignKey("seminars.id"))
    name: Mapped[str]
    version_number: Mapped[int]
    created_at: Mapped[str] = mapped_column(default=utc_now)
    criteria: Mapped[list[EvaluationCriterion]] = relationship(
        order_by=EvaluationCriterion.position, passive_deletes="all"
    )
