# Seminare

## Seminar anlegen

```http
POST {{baseUrl}}/seminars
```

```json
{
  "name": "Software Engineering for AI-Systems",
  "semester": "WS 2026/27"
}
```

- Optional · `description`
- `201` · `seminar_id` → `{{seminarId}}`
- `409` · Name im Semester bereits vergeben

## Bestehendes Seminar auswählen

```http
GET {{baseUrl}}/seminars
```

- `id` des Seminars → `{{seminarId}}`
- [PDF hochladen](documents.md) und [Kriterienkatalog hinterlegen](evaluation_catalogs.md) · beliebige Reihenfolge
