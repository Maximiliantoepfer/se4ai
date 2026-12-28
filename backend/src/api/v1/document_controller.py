from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse

from ...core.exceptions import DuplicatePDF
from ...modules.documents.document_component import (
    DocumentNotFound,
    DocumentTooLarge,
    InvalidPDF,
    SeminarNotFound,
)
from ...modules.documents.schemas import DocumentResponse, DocumentUploadResponse

router = APIRouter(tags=["Documents"])


@router.get("/seminars/{seminar_id}/documents", responses={404: {}})
def list_documents(request: Request, seminar_id: UUID) -> list[DocumentResponse]:
    try:
        return request.app.state.document_component.get_by_seminar(str(seminar_id))
    except SeminarNotFound as exc:
        raise HTTPException(404, "Seminar nicht gefunden.") from exc


@router.post("/documents", status_code=201, responses={404: {}, 409: {}, 413: {}, 415: {}})
def upload_document(
    request: Request,
    seminar_id: Annotated[UUID, Form()],
    file: UploadFile,
    title: Annotated[str | None, Form()] = None,
) -> DocumentUploadResponse:
    try:
        return request.app.state.document_component.upload(
            str(seminar_id), file.file, file.filename or "document.pdf", title
        )
    except SeminarNotFound as exc:
        raise HTTPException(404, "Seminar nicht gefunden.") from exc
    except DuplicatePDF as exc:
        raise HTTPException(409, "Diese PDF ist in diesem Seminar bereits vorhanden.") from exc
    except DocumentTooLarge as exc:
        raise HTTPException(413, "Maximale Dateigröße von 20 MiB überschritten.") from exc
    except InvalidPDF as exc:
        raise HTTPException(415, "PDF-Datei erwartet.") from exc


@router.get(
    "/documents/{document_id}/file",
    response_class=FileResponse,
    responses={200: {"content": {"application/pdf": {}}}, 404: {}},
)
def download_document(request: Request, document_id: UUID) -> FileResponse:
    try:
        path, filename = request.app.state.document_component.download(str(document_id))
    except DocumentNotFound as exc:
        raise HTTPException(404, "Dokument oder PDF nicht gefunden.") from exc
    return FileResponse(path, media_type="application/pdf", filename=filename)


@router.delete("/documents/{document_id}", status_code=204, responses={404: {}})
def delete_document(request: Request, document_id: UUID) -> Response:
    """Löscht das Dokument mit allen Versionen, PDFs und Quellenankern."""
    try:
        request.app.state.document_component.delete(str(document_id))
    except DocumentNotFound as exc:
        raise HTTPException(404, "Dokument nicht gefunden.") from exc
    return Response(status_code=204)
