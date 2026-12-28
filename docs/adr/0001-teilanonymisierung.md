# ADR 0001 · Teilanonymisierung von PDF-Texten

- Ziel · Fachbegriffe und zitierte Autoren erhalten
- Automatisch · E-Mail-Adressen, Telefonnummern, gekennzeichnete Matrikelnummern
- Optional · `student_name` beim ersten Upload → `<STUDENT>` im extrahierten Text
- Abgleich · vollständiger Name pro Textblock, unabhängig von Groß- und Kleinschreibung
- Speicherung · Klartext in SQLite pro Dokument, auch für Folgeversionen und erneute Verarbeitung
- Unverändert · Original-PDF, Dateiname, Titel
