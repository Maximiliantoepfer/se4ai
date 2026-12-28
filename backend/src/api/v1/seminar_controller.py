from fastapi import APIRouter, HTTPException, Request

from ...core.exceptions import SeminarAlreadyExists
from ...modules.seminars.schemas import SeminarCreateRequest, SeminarCreateResponse, SeminarResponse

router = APIRouter(tags=["Seminars"])


@router.post("/seminars", status_code=201, responses={409: {}})
def create_seminar(request: Request, data: SeminarCreateRequest) -> SeminarCreateResponse:
    try:
        return request.app.state.seminar_component.create(data)
    except SeminarAlreadyExists as exc:
        raise HTTPException(409, "Dieser Seminarname ist im Semester bereits vergeben.") from exc


@router.get("/seminars")
def list_seminars(request: Request) -> list[SeminarResponse]:
    return request.app.state.seminar_component.get_all()
