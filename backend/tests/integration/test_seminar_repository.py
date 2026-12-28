import pytest

from src.core.exceptions import SeminarAlreadyExists
from src.infrastructure.database.repositories.seminar_repository import SeminarRepository


def test_create_and_read_seminar(session):
    seminars = SeminarRepository(session)
    seminar = seminars.create("Software Engineering", "WS 2026/27")
    session.commit()

    assert seminars.get_by_id(seminar.id).name == "Software Engineering"
    assert seminars.get_all() == [seminar]


def test_seminar_name_is_unique_per_semester(session):
    seminars = SeminarRepository(session)
    seminars.create("SE4AI", "WS 2026/27")
    seminars.create("SE4AI", "SS 2027")
    seminars.create("Datenbanken", "WS 2026/27")

    with pytest.raises(SeminarAlreadyExists):
        seminars.create("SE4AI", "WS 2026/27")
