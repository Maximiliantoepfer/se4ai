from sqlalchemy import UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base, new_id, utc_now


class Seminar(Base):
    __tablename__ = "seminars"
    __table_args__ = (UniqueConstraint("name", "semester", name="uq_seminars_name_semester"),)

    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    name: Mapped[str]
    description: Mapped[str | None]
    semester: Mapped[str]
    created_at: Mapped[str] = mapped_column(default=utc_now)
    updated_at: Mapped[str] = mapped_column(default=utc_now, onupdate=utc_now)
