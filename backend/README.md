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
