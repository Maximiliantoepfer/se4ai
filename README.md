# Randnotiz · SE4AI

Randnotiz soll Lehrpersonen beim Begutachten von Seminararbeiten unterstützen. Das Grundgerüst startet FastAPI und Qdrant ohne KI-Zugang.

## Lokal starten

- Docker mit Linux-Containern · Compose ≥ 2.24
- Lokale Einstellungen (optional) · `.env.example` → `.env`

```sh
docker compose up --build
```

- [Swagger UI](http://localhost:8000/docs) · [OpenAPI](http://localhost:8000/openapi.json) · [C4](docs/milestone02/C4/README.md)
- Stoppen mit `docker compose down`

## Entwicklung

- [Backend](backend/README.md) · uv, Tests, Migrationen
- [Frontend](frontend/README.md) · Vue.js, API

## KI-Profil wählen (optional)

| Anbieter | Profil | Schlüsseldatei |
| --- | --- | --- |
| ScaDS.AI | `.env.scadsai` | `secrets/scadsai_api_key.txt` |
| OpenAI | `.env.openai` | `secrets/openai_api_key.txt` |
| Helmholtz (Blablador) | `.env.helmholtz` | `secrets/helmholtz_api_key.txt` |

1. Beide Vorlagen des Anbieters ohne `.example` kopieren.
2. API-Key nur in die Schlüsseldatei eintragen.
3. Im Profil `AI_BASE_URL`, `LLM_MODEL` und `EMBEDDING_MODEL` prüfen.
4. Mit dem gewählten Profil starten, z. B. für ScaDS.AI

```sh
docker compose --env-file .env.scadsai up --build
```
