from sqlite3 import SQLITE_CONSTRAINT_UNIQUE

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ....core.exceptions import SeminarAlreadyExists
from ..models import Seminar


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
