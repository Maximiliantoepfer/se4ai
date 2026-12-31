# Gutachten

- [Finale Bewertung bestätigen](assessments.md#finale-bewertung-bestätigen) · `finalized_at` gesetzt · `id` → `{{assessmentId}}`

## Entwurf generieren

```http
POST {{baseUrl}}/assessments/{{assessmentId}}/report/generate
```

- Ohne Body · [KI-Profil](../../README.md#ki-profil-wählen-optional) mit Sprachmodell und API-Key
- Grundlage · finale Punkte und Kommentare der Lehrperson sowie Quellenbelege je Kriterium
- Erneuter Aufruf → gespeichertes Gutachten ohne neuen LLM-Aufruf
- `409` · finale Bewertung noch nicht bestätigt oder Generierung läuft
- `503` · KI-Konfiguration fehlt oder Generierung fehlgeschlagen

## Gutachten abrufen

```http
GET {{baseUrl}}/assessments/{{assessmentId}}/report
```

- `sections[].criterion_id` → `{{criterionId}}` · Anzeige je Abschnitt → `edited_text ?? ai_text`
- `source_anchor_ids` → `items[].ai_sources[].source_anchor.id` der Bewertung
- `404` · Gutachten noch nicht erstellt

## Abschnitte bearbeiten (optional)

```http
PATCH {{baseUrl}}/assessments/{{assessmentId}}/report
```

```json
{
  "sections": [
    {
      "criterion_id": "{{criterionId}}",
      "edited_text": "Die Methodenwahl ist nachvollziehbar begründet."
    }
  ]
}
```

- Ein oder mehrere Abschnitte · `"edited_text": null` → zurück zum KI-Original
- `ai_text` und Quellenanker bleiben unverändert
- `422` · leerer Text, unbekanntes oder doppeltes Kriterium

## Gutachten freigeben

```http
POST {{baseUrl}}/assessments/{{assessmentId}}/report/finalize
```

- Ohne Body · `200` · `finalized_at` am Gutachten gesetzt · weiterhin abrufbar
- Nach Freigabe · `409` bei Bearbeitung oder erneuter Freigabe
