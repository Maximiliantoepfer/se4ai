# Eigenbewertung & KI-Abgleich

- [Dokumentversion](documents.md) mit `status = ready` · kein Suchindex erforderlich
- [Katalogversion](evaluation_catalogs.md) desselben Seminars → `{{catalogId}}`

## Entwurf anlegen

```http
POST {{baseUrl}}/documents/{{documentId}}/versions/{{versionId}}/assessments
```

```json
{
  "catalog_id": "{{catalogId}}"
}
```

- `201` · `draft` · `id` → `{{assessmentId}}` · `items[].criterion_id` → `{{criterionId}}`
- Löschschutz für Dokument und bewertete Version ab dem Entwurf

## Bewertungen einer Dokumentversion auflisten

```http
GET {{baseUrl}}/documents/{{documentId}}/versions/{{versionId}}/assessments
```

## Entwurf bearbeiten

```http
PATCH {{baseUrl}}/assessments/{{assessmentId}}
```

```json
{
  "items": [
    {
      "criterion_id": "{{criterionId}}",
      "reviewer_points": 8,
      "reviewer_comment": "Methodenwahl gut begründet."
    }
  ]
}
```

- Ein oder mehrere Kriterien · ganze Punkte von 0 bis `max_points` · Kommentar optional
- Feld weglassen → unverändert · `null` → zurücksetzen · `total_points` → aktuelle Summe
- `422` · ungültige Punkte, fremdes oder doppeltes Kriterium

## Eigenbewertung bestätigen

```http
POST {{baseUrl}}/assessments/{{assessmentId}}/submit
```

- Ohne Body · Punkte für alle Kriterien erforderlich
- `200` · `submitted` · `submitted_at` gesetzt · Eigenbewertung gesperrt
- `409` · unvollständige Bewertung oder bereits bestätigt

## KI-Bewertung starten

```http
POST {{baseUrl}}/assessments/{{assessmentId}}/generate
```

- Ohne Body · `submitted` · [KI-Profil](../../README.md#ki-profil-wählen-optional) mit Sprachmodell und API-Key
- Je Kriterium · [teilanonymisierter Dokumenttext](../adr/0001-teilanonymisierung.md) · ohne Punkte und Kommentare der Lehrperson
- `200` · `completed` · erneuter Aufruf → gespeichertes Ergebnis ohne neuen LLM-Aufruf
- `409` · Entwurf, laufende KI-Bewertung oder Dokumentversion nicht verfügbar
- `503` · KI-Konfiguration fehlt oder Generierung fehlgeschlagen · erneuter Versuch mit derselben ID

## Einzelbewertung & Punktevergleich abrufen

```http
GET {{baseUrl}}/assessments/{{assessmentId}}
```

- `draft` / `submitted` → KI-Felder `null` · `completed` → gleiche Antwort wie bei `/generate`
- Je Kriterium · `ai_reasoning` · `ai_sources[]` mit `text` und `source_anchor`
- `point_difference` = `ai_points` − `reviewer_points` · z. B. 6 − 8 = −2 · 0 = Übereinstimmung
- `total_point_difference` = `ai_total_points` − `total_points`
- Unzureichende Belege → `ai_points` und `point_difference` für das Kriterium `null`
- Mindestens ein `ai_points`-Wert fehlt → `ai_total_points` und `total_point_difference` ebenfalls `null`
- Herkunft · `ai_provider`, `ai_model`, `prompt_version`, `completed_at`

## Finale Bewertung bearbeiten (optional)

```http
PATCH {{baseUrl}}/assessments/{{assessmentId}}/final
```

```json
{
  "items": [
    {
      "criterion_id": "{{criterionId}}",
      "final_points": 9,
      "final_comment": "Methodenwahl nach Prüfung der Belege überzeugend."
    }
  ]
}
```

- Ab `completed` · Startwerte aus der Eigenbewertung · Eigenbewertung und KI-Abgleich unverändert
- Wie beim Entwurf · fehlende Punkte → `final_total_points` = `null`
- `409` · KI-Bewertung ausstehend oder finale Bewertung bereits bestätigt

## Finale Bewertung bestätigen

```http
POST {{baseUrl}}/assessments/{{assessmentId}}/finalize
```

- Ohne Body · `completed` · finale Punkte für alle Kriterien erforderlich
- `200` · `finalized_at` gesetzt · Bearbeitung gesperrt · Status bleibt `completed`
- `409` · KI-Bewertung ausstehend, finale Punkte unvollständig oder bereits bestätigt
- Nach Bestätigung → [Gutachten erstellen](review_reports.md)
