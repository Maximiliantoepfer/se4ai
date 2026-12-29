# ADR 0002 · Nutzer, Seminare und Bewertungen

- Aktuell · keine Nutzerkonten, daher noch keine `reviewer_id`
- Später · Nutzer ↔ Seminare über `seminar_users` (M:N) mit Rollen und Rechten je Seminar
- Zugriff über Seminarmitgliedschaft · Urheberschaft über `assessments.reviewer_id` als Fremdschlüssel auf `users.id`
- Mehrere Lehrpersonen · unabhängige Bewertungen derselben Dokument- und Katalogversion
- Migration · bestehende Bewertungen erhalten, unbekannte Urheberschaft offenlassen
- Bei Einführung der Konten · globale Eindeutigkeit von Seminarname und Semester überprüfen
