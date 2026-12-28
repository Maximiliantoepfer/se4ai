from sqlalchemy.orm import sessionmaker

from ...infrastructure.database.repositories.seminar_repository import SeminarRepository
from .schemas import SeminarCreateRequest, SeminarCreateResponse


class SeminarComponent:
    def __init__(self, session_factory: sessionmaker):
        self.session_factory = session_factory

    def create(self, data: SeminarCreateRequest) -> SeminarCreateResponse:
        with self.session_factory.begin() as session:
            seminar = SeminarRepository(session).create(data.name, data.semester, data.description)
            return SeminarCreateResponse(seminar_id=seminar.id)
