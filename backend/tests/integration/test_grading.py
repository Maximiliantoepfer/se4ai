from unittest.mock import Mock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from src.api.v1.grading_controller import router
from src.infrastructure.database.repositories.document_repository import DocumentRepository
from src.infrastructure.database.repositories.seminar_repository import SeminarRepository
from src.modules.grading.grading_component import GradingComponent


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
    app.state.grading_component = GradingComponent(sessionmaker(session.get_bind()), Mock(), Mock())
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
    items = [{"criterion_id": i["criterion_id"], "reviewer_points": 5} for i in data["items"]]
    items[-1]["reviewer_points"] = 11
    assert client.patch(url, json={"items": items}).status_code == 422
    assert client.post(f"{url}/submit").status_code == 409
    items[-1]["reviewer_points"] = 10
    assert client.patch(url, json={"items": items}).status_code == 200
    assert client.post(f"{url}/submit").status_code == 200
    assert client.patch(url, json={"items": items}).status_code == 409
