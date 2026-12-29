from sqlite3 import SQLITE_CONSTRAINT_UNIQUE

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ....core.exceptions import SeminarAlreadyExists
from ..models import EvaluationCatalog, EvaluationCriterion, Seminar


class SeminarRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, name: str, semester: str, description: str | None = None) -> Seminar:
        seminar = Seminar(name=name, semester=semester, description=description)
        self.session.add(seminar)
        try:
            self.session.flush()
        except IntegrityError as exc:
            if exc.orig.sqlite_errorcode == SQLITE_CONSTRAINT_UNIQUE:
                raise SeminarAlreadyExists from exc
            raise
        return seminar

    def get_by_id(self, seminar_id: str) -> Seminar | None:
        return self.session.get(Seminar, seminar_id)

    def get_all(self) -> list[Seminar]:
        return list(self.session.scalars(select(Seminar).order_by(Seminar.name)))

    def create_catalog(self, seminar_id: str, name: str, criteria: list[dict]) -> EvaluationCatalog:
        if not criteria:
            raise ValueError("A catalog requires at least one criterion")

        next_number = (
            select(func.coalesce(func.max(EvaluationCatalog.version_number), 0) + 1)
            .where(EvaluationCatalog.seminar_id == seminar_id)
            .scalar_subquery()
        )
        catalog = EvaluationCatalog(
            seminar_id=seminar_id,
            name=name,
            version_number=next_number,
            criteria=[
                EvaluationCriterion(position=i, **criterion)
                for i, criterion in enumerate(criteria, start=1)
            ],
        )
        self.session.add(catalog)
        self.session.flush()
        return catalog

    def get_catalog(self, catalog_id: str) -> EvaluationCatalog | None:
        return self.session.get(EvaluationCatalog, catalog_id)

    def get_latest_catalog(self, seminar_id: str) -> EvaluationCatalog | None:
        query = select(EvaluationCatalog).where(EvaluationCatalog.seminar_id == seminar_id)
        return self.session.scalar(query.order_by(EvaluationCatalog.version_number.desc()).limit(1))

    def get_catalogs(self, seminar_id: str) -> list[EvaluationCatalog]:
        query = select(EvaluationCatalog).where(EvaluationCatalog.seminar_id == seminar_id)
        return list(self.session.scalars(query.order_by(EvaluationCatalog.version_number.desc())))
