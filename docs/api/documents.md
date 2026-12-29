# Dokumente & Versionen

## PDF ins [Seminar](seminars.md) hochladen

```http
POST {{baseUrl}}/seminars/{{seminarId}}/documents
```

- form-data · `file` (File, PDF bis 20 MiB)
- Optional · `title`, `student_name` (Text, [Teilanonymisierung](../adr/0001-teilanonymisierung.md))
- `201` · `document_id` → `{{documentId}}` · `version_id` → `{{versionId}}`
- `409` · identische PDF im Seminar bereits vorhanden

## Dokumente auflisten & Metadaten abrufen

```http
GET {{baseUrl}}/seminars/{{seminarId}}/documents
GET {{baseUrl}}/documents/{{documentId}}
```

- `id` → `{{documentId}}` · `active_version_id` → aktive Version

## Neue Version hochladen & Versionen auflisten

```http
POST {{baseUrl}}/documents/{{documentId}}/versions
GET {{baseUrl}}/documents/{{documentId}}/versions
```

- POST · form-data · `file` (File, geänderte PDF bis 20 MiB)
- Automatisch aktiv bei `status = ready`
- GET · `id` der gewünschten Version → `{{versionId}}`

## Dokument bearbeiten & Version wechseln

```http
PATCH {{baseUrl}}/documents/{{documentId}}
```

```json
{
  "title": "Seminararbeit zu RAG",
  "active_version_id": "{{versionId}}"
}
```

- Nur geänderte Felder senden · Versionswechsel bei `status = ready`
- Neuer `student_name` → alle Versionen erneut verarbeiten
- `student_name: null` → Namen entfernen, bisherige Anonymisierung beibehalten

## Version erneut verarbeiten

```http
POST {{baseUrl}}/documents/{{documentId}}/versions/{{versionId}}/process
```

- Ohne Body · `status` und `index_status` für die [Suche](retrieval.md) prüfen

## Download · aktive oder ausgewählte Version

```http
GET {{baseUrl}}/documents/{{documentId}}/file
GET {{baseUrl}}/documents/{{documentId}}/file?version_id={{versionId}}
```

## Löschen · einzelne Version oder gesamtes Dokument

```http
DELETE {{baseUrl}}/documents/{{documentId}}/versions/{{versionId}}
DELETE {{baseUrl}}/documents/{{documentId}}
```

- Löschschutz ab Bewertungsentwurf · `409` für die betroffene Version und das gesamte Dokument
- Einzelversion · `409` bei aktiver oder letzter Version sowie während Verarbeitung oder Indexierung
- Dokument · alle Versionen inklusive PDFs, Quellenankern und Vektoren
