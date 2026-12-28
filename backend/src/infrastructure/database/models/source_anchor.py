from sqlalchemy import JSON, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from ..database import Base, new_id, utc_now


class SourceAnchor(Base):
    __tablename__ = "source_anchors"

    id: Mapped[str] = mapped_column(primary_key=True, default=new_id)
    document_version_id: Mapped[str] = mapped_column(
        ForeignKey("document_versions.id", ondelete="CASCADE"), index=True
    )
    page_number: Mapped[int]
    paragraph_number: Mapped[int | None]
    bounding_boxes: Mapped[list[list[float]]] = mapped_column(JSON)
    created_at: Mapped[str] = mapped_column(default=utc_now)
