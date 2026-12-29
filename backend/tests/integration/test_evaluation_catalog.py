import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from src.api.v1.seminar_controller import router
from src.modules.seminars.seminar_component import SeminarComponent


@pytest.fixture
def client(session):
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    app.state.seminar_component = SeminarComponent(sessionmaker(session.get_bind()))
    with TestClient(app) as client:
        yield client


def _catalogs_url(client, name="SE4AI"):
    seminar = client.post("/api/v1/seminars", json={"name": name, "semester": "WS 2026/27"})
    return f"/api/v1/seminars/{seminar.json()['seminar_id']}/catalogs"


@pytest.fixture
def catalog():
    criterion = {"name": "Methodik", "description": "Auswahl begründen", "max_points": 5}
    return {"name": "Kriterien", "criteria": [criterion]}


def test_create_and_update_catalog(client, catalog):
    url = _catalogs_url(client)
    first = client.post(url, json=catalog)
    assert first.status_code == 201

    catalog["criteria"][0]["max_points"] = 10
    assert client.post(url, json=catalog).json()["version_number"] == 2
    assert client.get(f"{url}/latest").json()["criteria"][0]["max_points"] == 10
    assert client.get(f"{url}/{first.json()['id']}").json()["criteria"][0]["max_points"] == 5


def test_reuse_catalog(client, catalog):
    source = _catalogs_url(client)
    target = _catalogs_url(client, "Datenbanken")
    original = client.post(source, json=catalog).json()
    copy = client.post(target, json=catalog).json()

    assert copy["id"] != original["id"]
    assert copy["version_number"] == 1
    assert client.get(f"{target}/latest").json()["criteria"][0]["name"] == "Methodik"


def test_import_catalog(client):
    url = _catalogs_url(client)
    csv = "Kriterium;Beschreibung;Maximalpunkte\nMethodik;Auswahl begründen;5"
    response = client.post(f"{url}/import", files={"file": ("Kriterien.csv", csv)})
    assert response.status_code == 201
    assert response.json()["name"] == "Kriterien"
    catalog = client.get(f"{url}/{response.json()['id']}").json()
    assert catalog["criteria"][0]["max_points"] == 5


def test_default_catalog(client):
    url = _catalogs_url(client)
    assert client.post(f"{url}/default").status_code == 201
    catalog = client.get(f"{url}/latest").json()
    assert sum(c["max_points"] for c in catalog["criteria"]) == 30


def test_catalog_versions(client):
    url = _catalogs_url(client)
    other = _catalogs_url(client, "Datenbanken")
    first = client.post(f"{url}/default").json()
    second = client.post(f"{url}/default").json()

    assert client.get(url).json() == [second, first]
    assert client.get(f"{url}/latest").json()["id"] == second["id"]
    assert client.get(f"{other}/{first['id']}").status_code == 404
