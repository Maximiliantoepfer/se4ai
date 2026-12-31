import json
from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from src.api.v1.grading_controller import router
from src.infrastructure.database.repositories.document_repository import DocumentRepository
from src.infrastructure.database.repositories.seminar_repository import SeminarRepository
from src.infrastructure.llm.llm_component import ContextWindowExceeded
from src.modules.documents.schemas import AnonymizedBlock, SourceAnchorResponse
from src.modules.grading.grading_component import GradingComponent, GradingConflict, GradingUnavailable
from src.modules.grading.schemas import CriterionRating, CriterionSummary, Finding, GeneratedReport


@pytest.fixture
def draft(session):
    seminars = SeminarRepository(session)
    documents = DocumentRepository(session)
    seminar = seminars.create("SE4AI", "WS 2026/27")
    criteria = [
        {"name": "Methodik", "description": "Methodenwahl", "max_points": 8},
        {"name": "Argumentation", "description": "Belege", "max_points": 10},
    ]
    catalog = seminars.create_catalog(seminar.id, "Test", criteria)
    document = documents.create(seminar.id, "RAG")
    version = documents.create_version(
        document, original_filename="rag.pdf", storage_key="v1.pdf", file_size=20, file_hash="a" * 64
    )
    documents.update_version_status(version.id, "ready")
    session.commit()

    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    llm = Mock(provider="test", llm_model="test-model", can_generate=True)
    app.state.grading_component = GradingComponent(sessionmaker(session.get_bind()), Mock(), llm)
    path = f"/api/v1/documents/{document.id}/versions/{version.id}/assessments"
    with TestClient(app) as client:
        response = client.post(path, json={"catalog_id": catalog.id})
        assert response.status_code == 201
        data = response.json()
        assert [item["criterion_id"] for item in data["items"]] == [c.id for c in catalog.criteria]
        yield client, path, data


def test_submit_assessment(draft):
    client, path, data = draft
    url = f"/api/v1/assessments/{data['id']}"
    assert client.get(path).json()[0]["id"] == data["id"]
    first, second = [item["criterion_id"] for item in data["items"]]
    client.patch(url, json={"items": [{"criterion_id": first, "reviewer_comment": "Gut"}]})
    items = [
        {"criterion_id": second, "reviewer_points": 0},
        {"criterion_id": first, "reviewer_points": 8},
    ]
    assert client.patch(url, json={"items": items}).status_code == 200
    assert client.post(f"{url}/submit").status_code == 200

    result = client.get(url).json()
    assert result["status"] == "submitted" and result["submitted_at"]
    assert result["total_points"] == 8
    assert [item["criterion_id"] for item in result["items"]] == [first, second]
    assert result["items"][0]["reviewer_comment"] == "Gut"


def test_rejects_invalid_or_locked_assessment(draft):
    client, _, data = draft
    url = f"/api/v1/assessments/{data['id']}"
    assert client.post(f"{url}/generate").status_code == 409
    items = [{"criterion_id": i["criterion_id"], "reviewer_points": 5} for i in data["items"]]
    items[-1]["reviewer_points"] = 11
    assert client.patch(url, json={"items": items}).status_code == 422
    assert client.post(f"{url}/submit").status_code == 409
    items[-1]["reviewer_points"] = 10
    assert client.patch(url, json={"items": items}).status_code == 200
    assert client.post(f"{url}/submit").status_code == 200
    assert client.patch(url, json={"items": items}).status_code == 409


@pytest.fixture
def submitted(draft):
    client, _, data = draft
    url = f"/api/v1/assessments/{data['id']}"
    items = [
        {"criterion_id": item["criterion_id"], "reviewer_points": 5, "reviewer_comment": "Nur intern"}
        for item in data["items"]
    ]
    client.patch(url, json={"items": items})
    assert client.post(f"{url}/submit").status_code == 200
    grading = client.app.state.grading_component
    blocks = [
        AnonymizedBlock(
            text=f"Text auf Seite {page}",
            source_anchor=SourceAnchorResponse(
                id=uuid4(), page_number=page, paragraph_number=1, bounding_boxes=[]
            ),
        )
        for page in range(1, 7)
    ]
    grading.document_component.get_anonymized_blocks.return_value = blocks
    return grading, data, blocks


def test_generate_assessment(submitted):
    grading, data, blocks = submitted
    generate = grading.llm_component.generate_structured
    generate.side_effect = [
        CriterionRating(points=8, reasoning="Gut begründet", block_indices=[5]),
        CriterionRating(points=None, reasoning="Belege fehlen", block_indices=[]),
    ]
    result = grading.generate_assessment(data["id"])
    first, second = result.items
    load = grading.document_component.get_anonymized_blocks
    assert load.call_count == 1 and load.call_args.args[1] == data["document_version_id"]
    for call in generate.call_args_list:
        prompt = call.args[1]
        assert "Nur intern" not in prompt
        assert [b["text"] for b in json.loads(prompt)["blocks"]] == [b.text for b in blocks]
    assert str(first.criterion_id) == data["items"][0]["criterion_id"]
    assert first.ai_points == 8 and first.ai_sources == [blocks[5]]
    assert second.ai_points is None and second.ai_sources == []
    assert first.point_difference == 3 and second.point_difference is None
    assert result.ai_total_points is None and result.total_point_difference is None


def test_recursive_summary_preserves_sources(submitted):
    grading, data, blocks = submitted
    blocks[0].text = "Methodik " * 100

    def generate(_, prompt, schema):
        parts = json.loads(prompt)["blocks"]
        if len(parts[0]["text"]) > 300:
            raise ContextWindowExceeded
        if schema is CriterionSummary:
            finding = Finding(text="Kurz", block_indices=parts[0]["block_indices"])
            return CriterionSummary(findings=[finding])
        return CriterionRating(points=6, reasoning="Belegt", block_indices=[0, 1])

    grading.llm_component.generate_structured.side_effect = generate
    first, _ = grading.generate_assessment(data["id"]).items
    assert first.ai_sources == blocks[:2]


@pytest.mark.parametrize("points, indices", [(9, [0]), (5, [0, 99]), (0, []), (None, [1])])
def test_rejects_invalid_rating(submitted, points, indices):
    grading, data, _ = submitted
    grading.llm_component.generate_structured.return_value = CriterionRating(
        points=points, reasoning="Bewertung", block_indices=indices
    )
    with pytest.raises(GradingUnavailable):
        grading.generate_assessment(data["id"])


def test_generate_persists_and_reuses_assessment(draft, submitted):
    client, _, _ = draft
    grading, data, blocks = submitted
    url = f"/api/v1/assessments/{data['id']}"
    generate = grading.llm_component.generate_structured
    generate.side_effect = [
        CriterionRating(points=5, reasoning="Belegt", block_indices=[5]),
        CriterionRating(points=0, reasoning="Kriterium nicht erfüllt", block_indices=[0]),
    ]

    result = client.post(f"{url}/generate").json()
    assert result["status"] == "completed" and result["completed_at"]
    assert result["ai_provider"] == "test" and result["ai_model"] == "test-model"
    assert result["prompt_version"] == "v2"
    item = result["items"][0]
    assert item["ai_points"] == 5 and item["ai_reasoning"] == "Belegt"
    assert item["ai_sources"] == [blocks[5].model_dump(mode="json")]
    assert [i["point_difference"] for i in result["items"]] == [0, -5]
    assert result["ai_total_points"] == 5 and result["total_point_difference"] == -5
    assert client.get(url).json() == result
    assert client.post(f"{url}/generate").json() == result
    assert generate.call_count == len(data["items"])


def test_retry_after_failed_generation(draft, submitted):
    client, _, _ = draft
    grading, data, _ = submitted
    url = f"/api/v1/assessments/{data['id']}"
    rating = CriterionRating(points=6, reasoning="Belegt", block_indices=[0])
    grading.llm_component.generate_structured.side_effect = [rating, RuntimeError(), rating, rating]

    assert client.post(f"{url}/generate").status_code == 503
    result = client.get(url).json()
    assert result["status"] == "submitted" and result["completed_at"] is None
    assert all(item["ai_points"] is None for item in result["items"])
    assert client.post(f"{url}/generate").json()["status"] == "completed"


def test_finalize_assessment(draft, submitted):
    client, _, data = draft
    grading, _, _ = submitted
    url = f"/api/v1/assessments/{data['id']}"
    generate = grading.llm_component.generate_structured
    generate.return_value = CriterionRating(points=6, reasoning="Gut", block_indices=[0])
    first = client.post(f"{url}/generate").json()["items"][0]
    assert first["final_points"] == 5 and first["final_comment"] == "Nur intern"

    change = {"criterion_id": first["criterion_id"], "final_points": 7, "final_comment": "Überzeugend"}
    assert client.patch(f"{url}/final", json={"items": [change]}).status_code == 200
    result = client.post(f"{url}/finalize").json()
    assert result["status"] == "completed" and result["finalized_at"]
    assert result["items"][0] == first | change
    assert result["final_total_points"] == 12
    assert client.get(url).json() == result
    assert client.patch(f"{url}/final", json={"items": [change]}).status_code == 409
    assert client.post(f"{url}/finalize").status_code == 409


def test_rejects_invalid_or_locked_final_assessment(draft, submitted):
    client, _, data = draft
    grading, _, _ = submitted
    url = f"/api/v1/assessments/{data['id']}"
    change = {"criterion_id": data["items"][0]["criterion_id"], "final_points": 9}
    assert client.patch(f"{url}/final", json={"items": [change]}).status_code == 409
    assert client.post(f"{url}/finalize").status_code == 409

    generate = grading.llm_component.generate_structured
    generate.return_value = CriterionRating(points=None, reasoning="Fehlt", block_indices=[])
    client.post(f"{url}/generate")
    assert client.patch(f"{url}/final", json={"items": [change]}).status_code == 422
    change["final_points"] = None
    assert client.patch(f"{url}/final", json={"items": [change | {"reviewer_points": 1}]}).status_code == 422
    assert client.patch(f"{url}/final", json={"items": [change]}).json()["final_total_points"] is None
    assert client.post(f"{url}/finalize").status_code == 409


@pytest.fixture
def assessed(submitted, anonymizer):
    grading, data, blocks = submitted
    grading.document_component.anonymizer = anonymizer
    generate = grading.llm_component.generate_structured
    generate.side_effect = [
        CriterionRating(points=6, reasoning="Belegt", block_indices=[2, 0]),
        CriterionRating(points=None, reasoning="Belege fehlen", block_indices=[]),
    ]
    grading.generate_assessment(data["id"])
    generate.reset_mock(side_effect=True)
    generate.return_value = GeneratedReport(
        sections=[
            {"criterion_index": 1, "text": "Belege fehlen.", "source_indices": []},
            {"criterion_index": 0, "text": "Gut begründet.", "source_indices": [0]},
        ]
    )
    return grading, data["id"], blocks, generate


def test_generate_report(draft, assessed):
    client, _, data = draft
    grading, assessment_id, blocks, generate = assessed
    change = {
        "criterion_id": data["items"][0]["criterion_id"],
        "final_points": 7,
        "final_comment": "Gut, a@test.de",
    }
    client.patch(f"/api/v1/assessments/{assessment_id}/final", json={"items": [change]})
    grading.finalize(assessment_id)

    report = grading.generate_report(assessment_id)
    first = json.loads(generate.call_args.args[1])["criteria"][0]
    assert first["final_points"] == 7 and first["final_comment"] == "Gut, <EMAIL_ADDRESS>"
    assert first["ai_sources"] == [
        {"source_index": 0, "text": blocks[2].text},
        {"source_index": 1, "text": blocks[0].text},
    ]
    assert str(report.sections[0].criterion_id) == change["criterion_id"]
    assert report.sections[0].source_anchor_ids == [blocks[2].source_anchor.id]
    assert report.sections[0].edited_text is None and report.finalized_at is None
    assert grading.generate_report(assessment_id) == report
    generate.assert_called_once()


def test_corrects_invalid_report_sources(assessed):
    grading, assessment_id, blocks, generate = assessed
    grading.finalize(assessment_id)
    draft = generate.return_value
    draft.sections[1].source_indices = [2]
    correction = GeneratedReport(sections=[{"criterion_index": 0, "text": "Neu", "source_indices": [1]}])
    generate.side_effect = [draft, correction]

    report = grading.generate_report(assessment_id)
    assert [c["criterion_index"] for c in json.loads(generate.call_args.args[1])["criteria"]] == [0]
    assert report.sections[0].ai_text == "Gut begründet."
    assert report.sections[0].source_anchor_ids == [blocks[0].source_anchor.id]


def test_rejects_invalid_report(draft, assessed):
    client, _, _ = draft
    grading, assessment_id, _, generate = assessed
    with pytest.raises(GradingConflict):
        grading.generate_report(assessment_id)
    generate.assert_not_called()

    grading.finalize(assessment_id)
    generate.return_value.sections[0].source_indices = [0]
    generate.return_value.sections[1].source_indices = [-1]
    url = f"/api/v1/assessments/{assessment_id}/report"
    assert client.post(f"{url}/generate").status_code == 503
    assert generate.call_count == 2
    assert client.get(url).status_code == 404


@pytest.fixture
def report(draft, assessed):
    client, _, _ = draft
    grading, assessment_id, _, _ = assessed
    grading.finalize(assessment_id)
    url = f"/api/v1/assessments/{assessment_id}/report"
    response = client.post(f"{url}/generate")
    assert response.status_code == 200
    return client, url, response.json()


def test_finalize_review_report(report):
    client, url, original = report
    first, second = original["sections"]
    change = {"criterion_id": first["criterion_id"], "edited_text": "Eigene Begründung."}
    other = {"criterion_id": second["criterion_id"], "edited_text": "Zweiter Abschnitt."}
    edited = client.patch(url, json={"sections": [change, other]}).json()
    assert edited["sections"] == [first | change, second | other]
    other["edited_text"] = None
    assert client.patch(url, json={"sections": [other]}).status_code == 200
    result = client.post(f"{url}/finalize").json()
    assert result["finalized_at"]
    assert result["sections"] == [first | change, second]
    assert client.get(url).json() == result


def test_rejects_invalid_or_locked_review_report(report):
    client, url, original = report
    change = {"criterion_id": original["sections"][0]["criterion_id"], "edited_text": "Überarbeitet"}
    unknown = {"criterion_id": str(uuid4()), "edited_text": "Unbekannt"}
    assert client.patch(url, json={"sections": [change, unknown]}).status_code == 422
    assert client.patch(url, json={"sections": [change, change]}).status_code == 422
    assert client.patch(url, json={"sections": [change | {"edited_text": " "}]}).status_code == 422
    assert client.patch(url, json={"sections": [change | {"ai_text": "Neu"}]}).status_code == 422
    assert client.get(url).json() == original
    assert client.post(f"{url}/finalize").status_code == 200
    assert client.patch(url, json={"sections": [change]}).status_code == 409
    assert client.post(f"{url}/finalize").status_code == 409
