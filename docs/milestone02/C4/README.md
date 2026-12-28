# Randnotiz · C4-Architektur

Die Diagramme beschreiben die Zielarchitektur. Der aktuelle Entwicklungsstand steht in der [Projekt-README](../../../README.md).

| Ebene | Originale | Überarbeiteter Entwurf |
| --- | --- | --- |
| C1 · Systemkontext | [PNG](initial/c1.png) · [PlantUML](initial/c1.puml) | [PNG](revised/c1.png) · [PlantUML](revised/c1.puml) |
| C2 · Container | [PNG](initial/c2.png) · [PlantUML](initial/c2.puml) | [PNG](revised/c2.png) · [PlantUML](revised/c2.puml) |
| C3 · Backend | [PNG](initial/c3.png) · [PlantUML](initial/c3.puml) | [PNG](revised/c3.png) · [PlantUML](revised/c3.puml) |

Die Quellen in `initial/` wurden aus den drei Originalbildern vom GitLab rekonstruiert.

Änderungen am Entwurf gehören in `revised/`.


## Rendern mit Docker

Im Projektstamm aktualisiert der folgende Befehl alle drei PNGs in `revised/`. Er funktioniert in PowerShell und Bash unabhängig vom laufenden Backend. Nur der Ordner `revised/` wird eingebunden.

```sh
docker run --rm --mount "type=bind,source=${PWD}/docs/milestone02/C4/revised,target=/diagrams" ghcr.io/plantuml/plantuml:1.2026.9 -charset UTF-8 -tpng "/diagrams/*.puml"
```
