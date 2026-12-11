# Proposal

## Why

Der Compose-Stack betreibt derzeit alle Dienste in einem einzigen Bridge-Netz (`mintfv-network`, `172.20.0.0/16`). Ein kompromittierter Container – etwa ein Web-Frontend, ein MCP-Server oder der Mail-Relay – kann damit ungehindert alle anderen Dienste erreichen, inklusive Datenbanken und der Selfservice-Verwaltung. Die Segmentierung begrenzt laterale Bewegung auf die Verbindungen, die jeder Dienst für seine Aufgabe tatsächlich braucht.

## What Changes

- Neue interne Docker-Netze: `data` (Grafana/Node-RED ↔ InfluxDB), `mqtt` (Mosquitto ↔ nginx/Node-RED), `mail` (SMTP-Relay ↔ Grafana/Selfservice) und `mcp` (mcp-grafana ↔ Grafana).
- `mintfv-network` bleibt als Web-/Edge-Netz bestehen (nginx und die von ihm proxied Dienste); es verliert die Datenbank-, Mail- und Broker-Rollen.
- Ein `egress`-Netz mit Internetzugang nur für `certbot` und `smtp-relay`.
- Feste IPv4-Subnetze pro Netz, damit der SMTP-Relay-Filter `RELAY_FROM_HOSTS` gezielt auf das Mail-Netz zeigen kann (statt der pauschalen `172.20.0.0/16`).
- `certbot-init`, `mosquitto-admin` und `mosquitto-reload` erhalten `network_mode: none` (kein Netzbedarf).
- Die bestehende Dokumentation (Architektur, Doku-Code-Abgleich) wird vom Vorschlag auf den umgesetzten Ist-Stand gezogen.

## Capabilities

### New Capabilities

- `network-segmentation`: Netzwerkzuordnung der Compose-Dienste, Erreichbarkeitsregeln zwischen den Netzen und der Betrieb interner Netze ohne Internetzugang.

### Modified Capabilities

<!-- Keine bestehenden Capability-Anforderungen ändern sich; stack-lifecycle bleibt unverändert. -->

## Impact

- `docker-compose.yaml`: Netzdefinitionen und `networks:`-Zuordnung aller Dienste.
- `smtp-relay`: `RELAY_FROM_HOSTS` muss auf das Mail-Subnetz angepasst werden.
- Tests: Der Playwright-Runner bleibt auf `mintfv-network`; die E2E-Suites erreichen ihre Ziele weiterhin, weil alle Web-Backends auf diesem Netz bleiben.
- Doku: `docs/Projekt-Meta-Doku/02_Architektur_Uebersicht.md`, `10_Doku_Code_Abgleich_2026-11.md`, ggf. `AGENTS.md`.
