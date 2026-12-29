from pathlib import PureWindowsPath
from typing import BinaryIO

from sqlalchemy.orm import sessionmaker

from ...infrastructure.database.repositories.seminar_repository import SeminarRepository
from .catalog_parser import load_default_catalog, parse_catalog
from .schemas import (
    EvaluationCatalogDetailResponse,
    EvaluationCatalogResponse,
    SeminarCreateRequest,
    SeminarCreateResponse,
    SeminarResponse,
)


class SeminarComponent:
    def __init__(self, session_factory: sessionmaker):
        self.session_factory = session_factory

    def create(self, data: SeminarCreateRequest) -> SeminarCreateResponse:
        with self.session_factory.begin() as session:
            seminar = SeminarRepository(session).create(data.name, data.semester, data.description)
            return SeminarCreateResponse(seminar_id=seminar.id)

    def get_all(self) -> list[SeminarResponse]:
        with self.session_factory() as session:
            seminars = SeminarRepository(session).get_all()
            return [SeminarResponse.model_validate(seminar) for seminar in seminars]

    def import_catalog(
        self, seminar_id: str, file: BinaryIO, filename: str, name: str | None = None
    ) -> EvaluationCatalogResponse | None:
        name = (name or "").strip() or PureWindowsPath(filename).stem
        return self.create_catalog(seminar_id, name, parse_catalog(file, filename))

    def use_default_catalog(self, seminar_id: str) -> EvaluationCatalogResponse | None:
        return self.create_catalog(seminar_id, "Standardkatalog", load_default_catalog())

    def create_catalog(
        self, seminar_id: str, name: str, criteria: list[dict]
    ) -> EvaluationCatalogResponse | None:
        with self.session_factory.begin() as session:
            repository = SeminarRepository(session)
            if repository.get_by_id(seminar_id) is None:
                return None
            catalog = repository.create_catalog(seminar_id, name, criteria)
            return EvaluationCatalogResponse.model_validate(catalog)

    def get_catalog(
        self, seminar_id: str, catalog_id: str | None = None
    ) -> EvaluationCatalogDetailResponse | None:
        with self.session_factory() as session:
            repository = SeminarRepository(session)
            catalog = (
                repository.get_catalog(catalog_id)
                if catalog_id is not None
                else repository.get_latest_catalog(seminar_id)
            )
            if catalog is None or catalog.seminar_id != seminar_id:
                return None
            return EvaluationCatalogDetailResponse.model_validate(catalog)

    def get_catalogs(self, seminar_id: str) -> list[EvaluationCatalogResponse] | None:
        with self.session_factory() as session:
            repository = SeminarRepository(session)
            if repository.get_by_id(seminar_id) is None:
                return None
            catalogs = repository.get_catalogs(seminar_id)
            return [EvaluationCatalogResponse.model_validate(catalog) for catalog in catalogs]
