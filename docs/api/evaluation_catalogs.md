# Kriterienkataloge

- [Seminar](seminars.md) auswählen · `{{seminarId}}`
- Jeder POST → neue Version im Seminar · `201` · `id` → `{{catalogId}}`

## Standardkatalog übernehmen

```http
POST {{baseUrl}}/seminars/{{seminarId}}/catalogs/default
```

- Ohne Body · [Standardkatalog](../../backend/src/modules/seminars/default_evaluation_catalog.csv) · 30 Punkte

## CSV oder Excel importieren

```http
POST {{baseUrl}}/seminars/{{seminarId}}/catalogs/import
```

- form-data · `file` (File, CSV in UTF-8 oder XLSX, bis 20 MiB) · optional `name` (Text)
- Pflichtspalten · `Kriterium`, `Beschreibung`, `Maximalpunkte` (positive ganze Zahl)
- Optional · `Orientierung` · weitere Spalten → `additional_context`

## Erstellen, bearbeiten & wiederverwenden

```http
POST {{baseUrl}}/seminars/{{seminarId}}/catalogs
```

```json
{
  "name": "Seminararbeit",
  "criteria": [
    {
      "name": "Methodik",
      "description": "Nachvollziehbarkeit der Methodenwahl",
      "max_points": 10,
      "guidance": "Auswahl der Quellen begründen"
    }
  ]
}
```

- Bearbeiten · `name` und vollständige `criteria` senden · ohne IDs, Positionen und Versionsdaten
- Wiederverwenden · denselben Body mit der `{{seminarId}}` des Zielseminars senden

## Abrufen · Versionshistorie, neueste oder ausgewählte Version

```http
GET {{baseUrl}}/seminars/{{seminarId}}/catalogs
GET {{baseUrl}}/seminars/{{seminarId}}/catalogs/latest
GET {{baseUrl}}/seminars/{{seminarId}}/catalogs/{{catalogId}}
```
