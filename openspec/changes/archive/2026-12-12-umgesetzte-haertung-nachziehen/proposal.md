# Proposal

## Why

Mehrere Härtungsmaßnahmen wurden im Laufe der vorherigen Arbeiten bereits im Code, in der Compose-Konfiguration oder in der Doku umgesetzt, aber nie in `openspec/specs/` überführt. Die Specs beschreiben damit nicht den tatsächlichen Ist-Stand. Dieser Change zieht die vorhandenen Maßnahmen nach, ohne neuen Code zu schreiben.

## What Changes

- Neue Capability `container-runtime-hardening`: Rechtebegrenzung für `mcp-grafana` und `decap-cms`, schreibgeschütztes Grafana-Provisioning.
- Neue Capability `transport-session-hardening`: SMTP-Zertifikatsprüfung, Mosquitto-Ressourcenlimits, ProxyFix und sichere Session-Cookies.
- Erweiterung von `ci-quality-gates`: Least-Privilege-Workflow-Token und Dependency-/Image-Scanning.
- Neue Capability `backup-protection`: Verschlüsselung sensibler Backup-Daten.
- Tasks enthalten ausschließlich Verifikation des bestehenden Stands und die Doku-Aktualisierung.

## Capabilities

### New Capabilities

- `container-runtime-hardening`: Laufzeitrechte und Dateizugriffe der Container.
- `transport-session-hardening`: Transport-/Session-Schutz von SMTP, MQTT und Selfservice.
- `backup-protection`: Anforderungen an die Sicherung sensibler Daten.

### Modified Capabilities

- `ci-quality-gates`: Token-Berechtigungen und Scanning-Schritte als neue Anforderungen ergänzen.

## Impact

Keine Code-Änderung. Betroffen sind nur `openspec/specs/` sowie der Nachtrag im Doku-Code-Abgleich. Verifikation gegen `docker-compose.yaml`, `mosquitto.conf`, Selfservice-Config, CI-Workflow und `BACKUP.md`.
