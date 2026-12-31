from collections.abc import Iterator
from contextlib import contextmanager
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request

from ...modules.grading.grading_component import (
    GradingComponent,
    GradingConflict,
    GradingNotFound,
    GradingUnavailable,
    InvalidAssessment,
)
from ...modules.grading.schemas import (
    AssessmentCreate,
    AssessmentDetailResponse,
    AssessmentResponse,
    AssessmentUpdate,
    FinalAssessmentUpdate,
    ReviewReportResponse,
    ReviewReportUpdate,
)

router = APIRouter(tags=["Grading"])
ASSESSMENTS = "/documents/{document_id}/versions/{version_id}/assessments"
ASSESSMENT = "/assessments/{assessment_id}"
REPORT = ASSESSMENT + "/report"


@contextmanager
def _grading(request: Request) -> Iterator[GradingComponent]:
    try:
        yield request.app.state.grading_component
    except GradingNotFound as exc:
        raise HTTPException(404, str(exc)) from exc
    except GradingConflict as exc:
        raise HTTPException(409, str(exc)) from exc
    except InvalidAssessment as exc:
        raise HTTPException(422, str(exc)) from exc
    except GradingUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc


@router.post(ASSESSMENTS, status_code=201, responses={404: {}, 409: {}})
def create_assessment(
    request: Request, document_id: UUID, version_id: UUID, data: AssessmentCreate
) -> AssessmentDetailResponse:
    with _grading(request) as grading:
        return grading.create(str(document_id), str(version_id), str(data.catalog_id))


@router.get(ASSESSMENTS, responses={404: {}})
def list_assessments(request: Request, document_id: UUID, version_id: UUID) -> list[AssessmentResponse]:
    with _grading(request) as grading:
        return grading.get_by_version(str(document_id), str(version_id))


@router.get(ASSESSMENT, responses={404: {}})
def get_assessment(request: Request, assessment_id: UUID) -> AssessmentDetailResponse:
    with _grading(request) as grading:
        return grading.get_by_id(str(assessment_id))


@router.patch(ASSESSMENT, responses={404: {}, 409: {}})
def update_assessment(
    request: Request, assessment_id: UUID, data: AssessmentUpdate
) -> AssessmentDetailResponse:
    with _grading(request) as grading:
        return grading.update(str(assessment_id), data)


@router.post(ASSESSMENT + "/submit", responses={404: {}, 409: {}})
def submit_assessment(request: Request, assessment_id: UUID) -> AssessmentDetailResponse:
    with _grading(request) as grading:
        return grading.submit(str(assessment_id))


@router.post(ASSESSMENT + "/generate", responses={404: {}, 409: {}, 503: {}})
def generate_assessment(request: Request, assessment_id: UUID) -> AssessmentDetailResponse:
    with _grading(request) as grading:
        return grading.generate_assessment(str(assessment_id))


@router.patch(ASSESSMENT + "/final", responses={404: {}, 409: {}})
def update_final_assessment(
    request: Request, assessment_id: UUID, data: FinalAssessmentUpdate
) -> AssessmentDetailResponse:
    with _grading(request) as grading:
        return grading.update(str(assessment_id), data)


@router.post(ASSESSMENT + "/finalize", responses={404: {}, 409: {}})
def finalize_assessment(request: Request, assessment_id: UUID) -> AssessmentDetailResponse:
    with _grading(request) as grading:
        return grading.finalize(str(assessment_id))


@router.post(REPORT + "/generate", responses={404: {}, 409: {}, 503: {}})
def generate_report(request: Request, assessment_id: UUID) -> ReviewReportResponse:
    with _grading(request) as grading:
        return grading.generate_report(str(assessment_id))


@router.get(REPORT, responses={404: {}})
def get_report(request: Request, assessment_id: UUID) -> ReviewReportResponse:
    with _grading(request) as grading:
        return grading.get_report(str(assessment_id))


@router.patch(REPORT, responses={404: {}, 409: {}})
def update_report(
    request: Request, assessment_id: UUID, data: ReviewReportUpdate
) -> ReviewReportResponse:
    with _grading(request) as grading:
        return grading.update_report(str(assessment_id), data)


@router.post(REPORT + "/finalize", responses={404: {}, 409: {}})
def finalize_report(request: Request, assessment_id: UUID) -> ReviewReportResponse:
    with _grading(request) as grading:
        return grading.finalize_report(str(assessment_id))
