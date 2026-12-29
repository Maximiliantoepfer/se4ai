from contextlib import contextmanager
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse

from ...core.exceptions import DuplicatePDF, SearchUnavailable
from ...modules.documents.document_component import (
    AssessmentExists,
    DocumentNotFound,
    DocumentTooLarge,
    IndexNotReady,
    InvalidPDF,
    SeminarNotFound,
    VersionUnavailable,
)
from ...modules.documents.schemas import (
    DocumentDetailResponse,
    DocumentResponse,
    DocumentSearchRequest,
    DocumentSearchResult,
    DocumentUpdateRequest,
    DocumentUploadResponse,
    DocumentVersionResponse,
)

router = APIRouter(tags=["Documents"])
UPLOAD_RESPONSES = {404: {}, 409: {}, 413: {}, 415: {}}


@router.get("/seminars/{seminar_id}/documents", responses={404: {}})
def list_documents(request: Request, seminar_id: UUID) -> list[DocumentResponse]:
    try:
        return request.app.state.document_component.get_by_seminar(str(seminar_id))
    except SeminarNotFound as exc:
        raise HTTPException(404, "Seminar nicht gefunden.") from exc


@router.post("/seminars/{seminar_id}/documents", status_code=201, responses=UPLOAD_RESPONSES)
def upload_document(
    request: Request,
    seminar_id: UUID,
    file: UploadFile,
    title: Annotated[str | None, Form()] = None,
    student_name: Annotated[
        str | None,
        Form(
            description="Vollständiger Name. Für alle Versionen gespeichert und im Text durch "
            "`<STUDENT>` ersetzt. Ohne Angabe bleiben Namen erhalten. Original-PDF unverändert."
        ),
    ] = None,
) -> DocumentUploadResponse:
    with _handle_upload_errors():
        return request.app.state.document_component.upload(
            str(seminar_id), file.file, file.filename or "document.pdf", title, student_name
        )


@router.get("/documents/{document_id}", responses={404: {}})
def get_document(request: Request, document_id: UUID) -> DocumentDetailResponse:
    try:
        return request.app.state.document_component.get_by_id(str(document_id))
    except DocumentNotFound as exc:
        raise HTTPException(404, "Dokument nicht gefunden.") from exc


@router.patch("/documents/{document_id}", responses={404: {}, 409: {}})
def update_document(
    request: Request, document_id: UUID, data: DocumentUpdateRequest
) -> DocumentDetailResponse:
    try:
        return request.app.state.document_component.update(str(document_id), data)
    except DocumentNotFound as exc:
        raise HTTPException(404, "Dokument oder Version nicht gefunden.") from exc
    except VersionUnavailable as exc:
        raise HTTPException(409, "Nur erfolgreich verarbeitete Versionen sind aktivierbar.") from exc


@router.get("/documents/{document_id}/versions", responses={404: {}})
def list_versions(request: Request, document_id: UUID) -> list[DocumentVersionResponse]:
    try:
        return request.app.state.document_component.get_versions(str(document_id))
    except DocumentNotFound as exc:
        raise HTTPException(404, "Dokument nicht gefunden.") from exc


@router.post("/documents/{document_id}/versions", status_code=201, responses=UPLOAD_RESPONSES)
def upload_version(request: Request, document_id: UUID, file: UploadFile) -> DocumentUploadResponse:
    with _handle_upload_errors():
        return request.app.state.document_component.upload_version(
            str(document_id), file.file, file.filename or "document.pdf"
        )


@router.delete(
    "/documents/{document_id}/versions/{version_id}",
    status_code=204,
    responses={404: {}, 409: {}, 503: {}},
)
def delete_version(request: Request, document_id: UUID, version_id: UUID) -> Response:
    """Löscht eine inaktive Version samt PDF, Textblöcken, Quellenankern und Vektoren."""
    try:
        request.app.state.document_component.delete_version(str(document_id), str(version_id))
    except DocumentNotFound as exc:
        raise HTTPException(404, "Dokumentversion nicht gefunden.") from exc
    except AssessmentExists as exc:
        raise HTTPException(409, "Für diese Version liegt bereits eine Bewertung vor.") from exc
    except VersionUnavailable as exc:
        raise HTTPException(
            409, "Die Version ist aktiv, die einzige oder wird gerade verarbeitet."
        ) from exc
    except SearchUnavailable as exc:
        raise HTTPException(503, "Vektorspeicher nicht verfügbar.") from exc
    return Response(status_code=204)


@router.post("/documents/{document_id}/versions/{version_id}/process", responses={404: {}})
def process_version(request: Request, document_id: UUID, version_id: UUID) -> DocumentUploadResponse:
    try:
        return request.app.state.document_component.process_version(str(document_id), str(version_id))
    except DocumentNotFound as exc:
        raise HTTPException(404, "Dokumentversion oder PDF nicht gefunden.") from exc


@router.post(
    "/documents/{document_id}/versions/{version_id}/search",
    responses={404: {}, 409: {}, 503: {}},
)
def search_version(
    request: Request, document_id: UUID, version_id: UUID, data: DocumentSearchRequest
) -> list[DocumentSearchResult]:
    """Durchsucht eine PDF-Version und liefert die ähnlichsten Textstellen mit Quellenankern."""
    try:
        return request.app.state.document_component.search(
            str(document_id), str(version_id), data.query, data.limit
        )
    except DocumentNotFound as exc:
        raise HTTPException(404, "Dokumentversion nicht gefunden.") from exc
    except IndexNotReady as exc:
        raise HTTPException(409, "Kein aktueller Suchindex für diese Dokumentversion.") from exc
    except SearchUnavailable as exc:
        raise HTTPException(503, "Embedding-Dienst oder Vektorspeicher nicht verfügbar.") from exc


@contextmanager
def _handle_upload_errors():
    try:
        yield
    except SeminarNotFound as exc:
        raise HTTPException(404, "Seminar nicht gefunden.") from exc
    except DocumentNotFound as exc:
        raise HTTPException(404, "Dokument nicht gefunden.") from exc
    except DuplicatePDF as exc:
        raise HTTPException(409, "Diese PDF ist in diesem Seminar bereits vorhanden.") from exc
    except DocumentTooLarge as exc:
        raise HTTPException(413, "Maximale Dateigröße von 20 MiB überschritten.") from exc
    except InvalidPDF as exc:
        raise HTTPException(415, "PDF-Datei erwartet.") from exc


@router.get(
    "/documents/{document_id}/file",
    response_class=FileResponse,
    responses={200: {"content": {"application/pdf": {}}}, 404: {}, 409: {}},
)
def download_document(
    request: Request, document_id: UUID, version_id: UUID | None = None
) -> FileResponse:
    """Lädt die aktive Version oder die angegebene Version herunter."""
    try:
        path, filename = request.app.state.document_component.download(
            str(document_id), str(version_id) if version_id else None
        )
    except DocumentNotFound as exc:
        raise HTTPException(404, "Dokument oder PDF nicht gefunden.") from exc
    except VersionUnavailable as exc:
        raise HTTPException(409, "Keine aktive Dokumentversion.") from exc
    return FileResponse(path, media_type="application/pdf", filename=filename)


@router.delete("/documents/{document_id}", status_code=204, responses={404: {}, 409: {}})
def delete_document(request: Request, document_id: UUID) -> Response:
    """Löscht das Dokument mit allen Versionen, PDFs und Quellenankern."""
    try:
        request.app.state.document_component.delete(str(document_id))
    except DocumentNotFound as exc:
        raise HTTPException(404, "Dokument nicht gefunden.") from exc
    except AssessmentExists as exc:
        raise HTTPException(409, "Für dieses Dokument liegt bereits eine Bewertung vor.") from exc
    return Response(status_code=204)
