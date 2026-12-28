from src.infrastructure.database.repositories.seminar_repository import SeminarRepository


def test_create_and_read_seminar(session):
    seminars = SeminarRepository(session)
    seminar = seminars.create("Software Engineering", "WS 2026/27")
    session.commit()

    assert seminars.get_by_id(seminar.id).name == "Software Engineering"
    assert seminars.get_all() == [seminar]
