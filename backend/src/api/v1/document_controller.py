from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Form, HTTPException, Request, UploadFile

from ...core.exceptions import DuplicatePDF
from ...modules.documents.document_component import DocumentTooLarge, InvalidPDF, SeminarNotFound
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
