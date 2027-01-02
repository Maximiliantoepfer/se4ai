# Randnotiz Frontend

Die Weboberfläche für die Begutachtung von Seminararbeiten. Die Startansicht läuft eigenständig und verwendet Vue 3, TypeScript und Vue Router.

## Lokal starten

Voraussetzung ist Node.js 24 LTS ab Version 24.12 mit npm. Aus dem Repo-Stammverzeichnis:

```powershell
cd frontend
npm ci
npm run dev
```

Öffne die Adresse, die Vite im Terminal anzeigt.

## Ordnerstruktur

- `app/` enthält den Einstiegspunkt und die Wurzelkomponente der Vue-App.
- `app/pages/` enthält die Seiten, die in `app/router/` als Routen registriert werden.
- `public/` ist für statische Dateien vorgesehen, die Vite direkt ausliefert.
- `test/` enthält die Unit-Tests.

## Backend

Der geplante API-Präfix ist `/api/v1`. Nach dem [Backend-Start](../README.md) ist das [OpenAPI-Schema](http://localhost:8000/openapi.json) verfügbar.

## Prüfen und bauen

Führe die Befehle im Ordner `frontend/` aus.

| Befehl | Zweck |
| --- | --- |
| `npm run type-check` | TypeScript und Vue-Komponenten prüfen |
| `npm run lint` | ESLint ausführen |
| `npm run test:unit` | Vitest einmal ausführen |
| `npm run build` | Produktionsbuild in `dist/` erzeugen |
| `npm run preview` | Produktionsbuild lokal ansehen |
