# Eigenbewertung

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

## Bewertungen auflisten & Einzelbewertung abrufen

```http
GET {{baseUrl}}/documents/{{documentId}}/versions/{{versionId}}/assessments
GET {{baseUrl}}/assessments/{{assessmentId}}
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
