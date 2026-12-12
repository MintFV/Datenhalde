# container-runtime-hardening Specification

## Purpose

Beschreibt die Laufzeitrechte und Dateizugriffe der Container des Stacks, insbesondere für Dienste ohne eigenen Standard-Schutz.

## Requirements

### Requirement: MCP-Server läuft ohne Privilegien-Eskalation

`mcp-grafana` SHALL die Security-Vorgaben des Stacks erben: `no-new-privileges`, `cap_drop: ALL`, `read_only`, ein tmpfs für `/tmp` und Ressourcenlimits.

#### Scenario: Compose-Definition

- **WHEN** `docker compose config` ausgewertet wird
- **THEN** enthält der Dienst `security_opt: no-new-privileges:true`, `cap_drop: [ALL]`, `read_only: true`, ein tmpfs und `deploy.resources.limits`

### Requirement: Decap CMS läuft als Non-root

`decap-cms` SHALL mit einem festen Non-root-User (`1000:1000`) betrieben werden.

#### Scenario: Laufender Container

- **WHEN** im laufenden Container `id` ausgeführt wird
- **THEN** zeigt die Ausgabe `uid=1000(node) gid=1000(node)`

### Requirement: Grafana-Provisioning ist schreibgeschützt

Das Provisioning-Verzeichnis SHALL für Grafana nur lesend eingebunden sein.

#### Scenario: Compose-Definition

- **WHEN** `docker compose config` ausgewertet wird
- **THEN** ist `./grafana/provisioning:/etc/grafana/provisioning` mit `rw: false` eingebunden
