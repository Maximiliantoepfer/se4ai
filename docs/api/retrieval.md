# Retrieval · Dokumentversion durchsuchen

- [KI-Profil](../../README.md#ki-profil-wählen-optional) mit Embedding-Modell und API-Key · Qdrant
- [Dokumentversion](documents.md) auswählen · `status = ready` · `index_status = indexed`
- Bei fehlendem Index · Version mit konfiguriertem KI-Profil erneut verarbeiten

```http
POST {{baseUrl}}/documents/{{documentId}}/versions/{{versionId}}/search
```

```json
{
  "query": "Wie begründet die Arbeit die Auswahl der Methode?",
  "limit": 5
}
```

- `limit` · optional, 1–20, Standard 5
- Treffer · `chunk_index`, `text`, `score`, `source_anchors` mit Seitenzahl, Absatz und PDF-Koordinaten
- `409` · kein aktueller Suchindex
- `503` · Embedding-Dienst oder Qdrant nicht verfügbar
