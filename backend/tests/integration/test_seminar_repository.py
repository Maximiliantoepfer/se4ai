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


def test_create_and_read_evaluation_catalog(session):
    seminars = SeminarRepository(session)
    seminar = seminars.create("SE4AI", "WS 2026/27")
    context = {"Leitfrage": "Welche Quellen stützen die These?"}
    criteria = [
        {"name": "Methodik", "description": "Vorgehen begründen", "max_points": 10},
        {
            "name": "Argumentation",
            "description": "Thesen belegen",
            "max_points": 5,
            "additional_context": context,
        },
    ]
    catalog_id = seminars.create_catalog(seminar.id, "Standard", criteria).id
    session.commit()

    catalog = seminars.get_catalog(catalog_id)
    assert [(c.position, c.name) for c in catalog.criteria] == [(1, "Methodik"), (2, "Argumentation")]
    assert catalog.criteria[1].additional_context == context


def test_evaluation_catalog_versions(session):
    seminars = SeminarRepository(session)
    seminar = seminars.create("SE4AI", "WS 2026/27")
    other = seminars.create("SE4AI", "SS 2027")
    criterion = {"name": "Methodik", "description": "Vorgehen begründen", "max_points": 10}
    first = seminars.create_catalog(seminar.id, "Standard", [criterion])
    second = seminars.create_catalog(seminar.id, "Standard", [{**criterion, "max_points": 5}])
    separate = seminars.create_catalog(other.id, "Standard", [criterion])
    session.commit()

    assert (first.version_number, second.version_number, separate.version_number) == (1, 2, 1)
    assert seminars.get_latest_catalog(seminar.id) == second
    assert seminars.get_latest_catalog(other.id) == separate
    assert seminars.get_catalogs(seminar.id) == [second, first]
    assert (first.criteria[0].max_points, second.criteria[0].max_points) == (10, 5)
