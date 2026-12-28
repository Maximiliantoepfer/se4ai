from fastapi import APIRouter, Request

from ...modules.seminars.schemas import SeminarCreateRequest, SeminarCreateResponse, SeminarResponse

router = APIRouter(tags=["Seminars"])


@router.post("/seminars", status_code=201)
def create_seminar(request: Request, data: SeminarCreateRequest) -> SeminarCreateResponse:
    return request.app.state.seminar_component.create(data)


@router.get("/seminars")
def list_seminars(request: Request) -> list[SeminarResponse]:
    return request.app.state.seminar_component.get_all()
