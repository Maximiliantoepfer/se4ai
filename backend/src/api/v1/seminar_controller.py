from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Form, HTTPException, Request, UploadFile

from ...core.exceptions import SeminarAlreadyExists
from ...modules.seminars.schemas import (
    EvaluationCatalogCreate,
    EvaluationCatalogDetailResponse,
    EvaluationCatalogResponse,
    SeminarCreateRequest,
    SeminarCreateResponse,
    SeminarResponse,
)

router = APIRouter(tags=["Seminars"])
CATALOGS = "/seminars/{seminar_id}/catalogs"
MAX_CATALOG_SIZE = 20 * 1024 * 1024


@router.post("/seminars", status_code=201, responses={409: {}})
def create_seminar(request: Request, data: SeminarCreateRequest) -> SeminarCreateResponse:
    try:
        return request.app.state.seminar_component.create(data)
    except SeminarAlreadyExists as exc:
        raise HTTPException(409, "Dieser Seminarname ist im Semester bereits vergeben.") from exc


@router.get("/seminars")
def list_seminars(request: Request) -> list[SeminarResponse]:
    return request.app.state.seminar_component.get_all()


def _require_result[T](result: T | None) -> T:
    if result is None:
        raise HTTPException(404, "Seminar oder Kriterienkatalog nicht gefunden.")
    return result


@router.post(CATALOGS, status_code=201, responses={404: {}})
def create_catalog(
    request: Request, seminar_id: UUID, data: EvaluationCatalogCreate
) -> EvaluationCatalogResponse:
    """Speichert den vollständigen Kriterienkatalog als neue Version im Seminar."""
    catalog = request.app.state.seminar_component.create_catalog(str(seminar_id), **data.model_dump())
    return _require_result(catalog)


@router.post(CATALOGS + "/import", status_code=201, responses={404: {}, 413: {}, 415: {}})
def import_catalog(
    request: Request,
    seminar_id: UUID,
    file: UploadFile,
    name: Annotated[str | None, Form()] = None,
) -> EvaluationCatalogResponse:
    """Importiert CSV oder XLSX als neue Version. Ohne Namen gilt der Dateiname ohne Endung."""
    if file.size is not None and file.size > MAX_CATALOG_SIZE:
        raise HTTPException(413, "Maximale Dateigröße von 20 MiB überschritten.")
    filename = file.filename or ""
    if not filename.lower().endswith((".csv", ".xlsx")):
        raise HTTPException(415, "CSV- oder XLSX-Datei erwartet.")
    try:
        catalog = request.app.state.seminar_component.import_catalog(
            str(seminar_id), file.file, filename, name
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return _require_result(catalog)


@router.post(CATALOGS + "/default", status_code=201, responses={404: {}})
def use_default_catalog(request: Request, seminar_id: UUID) -> EvaluationCatalogResponse:
    """Übernimmt den Standardkatalog als neue Version."""
    return _require_result(request.app.state.seminar_component.use_default_catalog(str(seminar_id)))


@router.get(CATALOGS, responses={404: {}})
def list_catalogs(request: Request, seminar_id: UUID) -> list[EvaluationCatalogResponse]:
    return _require_result(request.app.state.seminar_component.get_catalogs(str(seminar_id)))


@router.get(CATALOGS + "/latest", responses={404: {}})
def get_latest_catalog(request: Request, seminar_id: UUID) -> EvaluationCatalogDetailResponse:
    return _require_result(request.app.state.seminar_component.get_catalog(str(seminar_id)))


@router.get(CATALOGS + "/{catalog_id}", responses={404: {}})
def get_catalog(
    request: Request, seminar_id: UUID, catalog_id: UUID
) -> EvaluationCatalogDetailResponse:
    catalog = request.app.state.seminar_component.get_catalog(str(seminar_id), str(catalog_id))
    return _require_result(catalog)
