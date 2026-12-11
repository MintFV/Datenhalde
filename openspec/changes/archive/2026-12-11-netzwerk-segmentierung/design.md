# Design

## Context

Siehe `proposal.md` für die Motivation. Ausgangslage: Alle Dienste hängen in einem Bridge-Netz `mintfv-network` (`172.20.0.0/16`); nur `mosquitto-admin` läuft ohne Netz. Die tatsächlich benötigten Verbindungen:

- nginx → selfservice, grafana, nodered, influxdb, decap-cms (HTTP) und mosquitto (MQTT-Stream 8883); nginx → www.mintarium-fv.de für `/assets/`.
- grafana → influxdb (Queries), smtp-relay (Alerts), mcp-grafana (MCP-Client).
- nodered → influxdb (Write), mosquitto (MQTT).
- selfservice → smtp-relay; schreibt Mosquitto-Passwd/ACL über ein Volume, nicht über das Netz.
- decap-cms → GitHub (OAuth-Tokenaustausch).
- certbot → Let's Encrypt; certbot-init nur Dateisystem.
- smtp-relay → smtp.ionos.de (Smarthost).
- mosquitto → keine ausgehenden Verbindungen.
- mosquitto-reload → kein Netz (nutzt geteilten PID-Namespace).

Der Playwright-Runner hängt sich an ein Netz und adressiert Dienste über ihre Compose-Namen; die InfluxDB-Suite spricht `influxdb:8181` direkt an.

## Goals / Non-Goals

**Goals:**
- Jeder Dienst erreicht nur die Peers, die er funktional braucht.
- Interne Netze ohne Internetzugang; nur Relay und Certbot haben Egress.
- Bestehende Betriebs- und Testabläufe (Endpunkte, Playwright, MQTT-Smoke, `mintfv.sh stop/start`) funktionieren weiter.
- Explizite Subnetze und dokumentierte Zuordnung.

**Non-Goals:**
- Mikrosegmentierung per iptables/nftables zwischen Containern desselben Netzes.
- TLS zwischen Containern oder gegenseitige Authentifizierung.
- Least-Privilege-InfluxDB-Tokens, Credential-Rotation und weitere Backlog-Punkte.
- Host-Firewall/SSH-Härtung.

## Decisions

### Netzmatrix

| Netz | Subnetz | `internal` | Mitglieder |
|---|---|---|---|
| `mintfv-network` (edge) | `172.20.0.0/16` | nein | nginx, selfservice, grafana, nodered, decap-cms |
| `data` | `172.21.0.0/24` | ja | nginx, grafana, nodered, influxdb |
| `mqtt` | `172.22.0.0/24` | ja | nginx, nodered, mosquitto |
| `mail` | `172.23.0.0/24` | ja | grafana, selfservice, smtp-relay |
| `mcp` | `172.24.0.0/24` | ja | grafana, mcp-grafana |
| `egress` | `172.25.0.0/24` | nein | certbot, smtp-relay |

`certbot-init`, `mosquitto-admin` und `mosquitto-reload` erhalten `network_mode: none`.

**Alternative:** Ein Netz pro Dienstpaar (maximale Isolation) – verworfen, weil die Pflege im Compose-File und die Anpassung der Testwerkzeuge unverhältnismäßig wachsen. **Alternative:** Status quo – verworfen, weil ein kompromittierter Container sonst alle Dienste erreicht.

### `mintfv-network` bleibt das Edge-Netz

Das bestehende Netz bleibt bestehen, damit der Playwright-Runner (`mintfv_mintfv-network`) und die nginx-Proxyrouten ohne Umbau funktionieren. Die Web-Apps teilen sich das Netz; sie sind ohnehin alle über nginx exponiert. InfluxDB, Mosquitto und das Relay werden daraus entfernt.

**Alternative:** nginx allein auf ein Edge-Netz und jede App in ein eigenes Paar-Netz – verworfen, weil dann alle E2E-Suites an mehrere Netze angebunden werden müssten.

### InfluxDB nur im Data-Netz

nginx tritt `data` ebenfalls bei, damit `/influxdb/` weiter proxied werden kann. Dadurch kann die InfluxDB-Suite des Playwright-Runners nicht mehr über `mintfv-network` laufen; der Runner wird für diese Suite an das Data-Netz angebunden (Auto-Erkennung über `docker network ls`, überschreibbar per `MINTFV_TEST_NETWORK`).

### Interne Netze mit `internal: true`

`data`, `mqtt`, `mail` und `mcp` haben keinen Default-Gateway. Container, die zusätzlich auf einem nicht-internen Netz hängen (nginx, grafana, nodered, selfservice, decap, smtp-relay), haben darüber weiterhin Egress – die Isolation gilt nur für die Verbindungen zwischen Diensten, nicht als Internet-Blockade für alle.

### SMTP-Relay-Filter anpassen

`RELAY_FROM_HOSTS` verliert `172.20.0.0/16` und bekommt `172.23.0.0/24` (Mail-Netz). Grafana und Selfservice verbinden sich über ihre Mail-Interface-Adresse, daher bleibt der Filter wirksam. `127.0.0.1`/`::1` bleiben für Tests via `docker compose exec`.

### Egress

`certbot` und `smtp-relay` teilen sich `egress`; beide brauchen ausgehende Verbindungen, aber keine Verbindung zu Anwendungsdiensten. Dass sie sich gegenseitig sehen, wird als geringes Risiko akzeptiert. `certbot-init` braucht kein Netz.

## Risks / Trade-offs

- [Dienst verliert benötigte Verbindung] → Vor der Umsetzung vollständiger Endpunkt-Test; bei Fehlschlag Rollback per `git checkout -- docker-compose.yaml` und `docker compose up -d --force-recreate`.
- [SMTP-Relay lehnt Grafana/Selfservice ab, weil die Quell-IP nicht in `RELAY_FROM_HOSTS` liegt] → Testmail nach der Umsetzung; Subnetz explizit prüfen.
- [InfluxDB-Suite des Playwright-Runners bricht] → Runner-Abschnitt in `run-tests.sh` anpassen und auf mintfv testen.
- [`mintfv.sh start` übernimmt keine Netzänderungen] → Beim Umsetzen `docker compose up -d --force-recreate` verwenden und danach den Stop/Start-Volltest laufen lassen.
- [Kurze Ausfallzeit während des Umbaus] → außerhalb der Nutzungszeit, mit sofortigem Rollback.
- [Subnetz-Kollisionen mit anderen Compose-Projekten auf dem Host] → feste, dokumentierte Bereiche `172.21`–`172.25`; vor der Umsetzung `docker network ls` prüfen.

## Migration Plan

1. Änderungen in `docker-compose.yaml` und `smtp-relay`-Umgebung vorbereiten; `docker compose config` validieren.
2. Auf mintfv testen: betroffene Dienste per `docker compose up -d --force-recreate` neu erzeugen, dann `./mintfv.sh stop`/`start`.
3. Verifizieren: Endpunkt-Checks (Selfservice, Grafana, Node-RED, nginx), MQTT-TLS, `./tests/mqtt-acl-smoke.sh` → `SMOKE_OK`, Testmail mit Empfangsprüfung, Playwright-Suites.
4. Bei Erfolg ins Repo übernehmen, committen; bei Fehlschlag sofort zurücksetzen (Compose-Datei aus dem letzten Commit, `up -d --force-recreate`).
