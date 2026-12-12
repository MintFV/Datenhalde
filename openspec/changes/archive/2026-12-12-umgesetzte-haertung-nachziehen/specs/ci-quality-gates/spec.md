# Spec Delta

## ADDED Requirements

### Requirement: CI-Token ist read-only

GitHub-Actions-Workflows SHALL mit `permissions: contents: read` ausgeführt werden, sofern sie keine Schreibrechte benötigen.

#### Scenario: Workflow-Konfiguration

- **WHEN** `ci.yml`, `e2e.yml` und `mqtt-smoke.yml` geprüft werden
- **THEN** enthält jede Workflow-Datei `permissions: contents: read`

### Requirement: CI führt Dependency- und Image-Scans aus

Die CI SHALL Python- und npm-Abhängigkeiten sowie das Selfservice-Image auf bekannte Schwachstellen prüfen.

#### Scenario: Scan-Job

- **WHEN** der Job `security-scan` in `ci.yml` ausgeführt wird
- **THEN** laufen `pip-audit`, `npm audit` für `/tests` und `/nodered/data` sowie ein Trivy-Image-Scan mit SHA-pinnter Action
