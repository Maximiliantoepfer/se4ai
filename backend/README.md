# Randnotiz · Backend

FastAPI · Python 3.12 · uv · SQLite · Alembic

## Setup & Tests

```sh
cd backend
uv sync --locked
uv run pytest
```

- Paket hinzufügen · `uv add <paket>`
- Paket entfernen · `uv remove <paket>`
- Gemeinsam committen · `pyproject.toml` und `uv.lock`

## Migrationen

- Lokal ab `backend/` · `../data/alembic.db` · Vorrang für gesetzte `DATABASE_URL`
- [Docker-Start](../README.md#lokal-starten) · automatisches `alembic upgrade head` im Datenbank-Volume

### Nach Modelländerungen

```sh
uv run alembic upgrade head
uv run alembic revision --autogenerate -m "add document language"
```

### Nach Prüfung der neuen Datei unter `migrations/versions/`

```sh
uv run alembic upgrade head
uv run alembic check
```

- Gemeinsam committen · Modelle und Migration

## API testen

- [Swagger UI](http://localhost:8000/docs) · Postman `{{baseUrl}}` = `http://localhost:8000/api/v1`
- JSON · Body → raw → JSON · Datei-Upload · Body → form-data

| API-Beispiele | Postman-Variablen aus der Antwort |
| --- | --- |
| [Seminare](../docs/api/seminars.md) | `seminar_id` → `{{seminarId}}` |
| [Dokumente & Versionen](../docs/api/documents.md) | `document_id` → `{{documentId}}` · `version_id` → `{{versionId}}` |
| [Retrieval](../docs/api/retrieval.md) | `{{documentId}}` und `{{versionId}}` aus dem PDF-Upload |
| [Kriterienkataloge](../docs/api/evaluation_catalogs.md) | `id` → `{{catalogId}}` |
| [Eigenbewertung & KI-Abgleich](../docs/api/assessments.md) | `id` → `{{assessmentId}}` · `items[].criterion_id` → `{{criterionId}}` |
| [Gutachten](../docs/api/review_reports.md) | `assessment_id` → `{{assessmentId}}` · `sections[].criterion_id` → `{{criterionId}}` |
