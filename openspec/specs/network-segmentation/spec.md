# network-segmentation Specification

## Purpose

Legt fest, wie die Dienste des Compose-Stacks auf getrennte Docker-Netze verteilt sind, welche Verbindungen zwischen ihnen erlaubt sind und wie interne Netze ohne Internetzugang betrieben werden.

## Requirements

### Requirement: Dienste gehören nur den benötigten Netzen an

Jeder Dienst des Stacks SHALL ausschließlich Mitglied der Netze sein, die er für seine Aufgabe benötigt. Die Zuordnung ist: `mintfv-network` (nginx, selfservice, grafana, nodered, decap-cms), `data` (nginx, grafana, nodered, influxdb), `mqtt` (nginx, nodered, mosquitto), `mail` (grafana, selfservice, smtp-relay), `mcp` (grafana, mcp-grafana) und `egress` (certbot, smtp-relay).

#### Scenario: Broker nur im MQTT-Netz

- **WHEN** der Stack läuft
- **THEN** ist `mosquitto` ausschließlich Mitglied von `mqtt` und nicht von `mintfv-network`, `data`, `mail`, `mcp` oder `egress`

#### Scenario: MCP-Server nur mit Grafana

- **WHEN** der Stack läuft
- **THEN** ist `mcp-grafana` ausschließlich Mitglied von `mcp`, und `grafana` ist das einzige weitere Mitglied dieses Netzes

#### Scenario: Mail-Relay getrennt vom Web-Tier

- **WHEN** der Stack läuft
- **THEN** ist `smtp-relay` Mitglied von `mail` und `egress`, aber nicht von `mintfv-network`, `data`, `mqtt` oder `mcp`

### Requirement: Web-Tier bleibt über das Edge-Netz erreichbar

nginx SHALL alle von ihm per HTTP proxied Dienste über `mintfv-network` erreichen können. Nach außen SHALL der Stack weiterhin nur die Ports 80, 443 und 8883 veröffentlichen.

#### Scenario: Alle Web-Routen funktionieren

- **WHEN** nach der Segmentierung `/`, `/selfservice/health`, `/grafana/api/health`, `/nodered/` und `/auth` über nginx abgefragt werden
- **THEN** antworten sie mit denselben Statuscodes wie vor der Änderung und nicht mit `502`

#### Scenario: Keine zusätzlichen veröffentlichten Ports

- **WHEN** `docker compose ps` oder `ss -tln` auf dem Host geprüft wird
- **THEN** sind nur die Ports 80, 443 und 8883 von außen erreichbar

### Requirement: InfluxDB ist nur über das Data-Netz erreichbar

`influxdb` SHALL ausschließlich Mitglied von `data` sein. Erreichbar ist es damit nur für nginx (Proxy-Route), Grafana und Node-RED.

#### Scenario: Selfservice erreicht InfluxDB nicht

- **WHEN** vom `selfservice`-Container eine Verbindung zu `influxdb:8181` aufgebaut wird
- **THEN** schlägt die Namensauflösung oder der Verbindungsaufbau fehl

#### Scenario: Grafana erreicht InfluxDB

- **WHEN** vom `grafana`-Container `http://influxdb:8181/health` abgefragt wird
- **THEN** antwortet InfluxDB mit HTTP 200

### Requirement: MQTT-Broker ist nur über das MQTT-Netz erreichbar

`mosquitto` SHALL ausschließlich Mitglied von `mqtt` sein. nginx (Stream-Proxy für 8883) und Node-RED SHALL das Netz teilen, andere Dienste nicht.

#### Scenario: Geräte verbinden sich weiterhin

- **WHEN** ein MQTT-Client sich über `mintfv.peddy.net:8883` verbindet
- **THEN** wird die TLS-Verbindung von nginx terminiert und an `mosquitto:1883` weitergeleitet

#### Scenario: Node-RED erreicht den Broker

- **WHEN** Node-RED startet
- **THEN** kann es `mosquitto:1883` erreichen und verbindet sich ohne Namensauflösungsfehler

### Requirement: Mailversand nur über das Mail-Netz

`smtp-relay` SHALL für Anwendungsdienste ausschließlich über `mail` erreichbar sein; das Netz SHALL nur von Grafana, Selfservice und dem Relay selbst geteilt werden. `RELAY_FROM_HOSTS` SHALL das Mail-Subnetz enthalten, damit beide Dienste senden dürfen.

#### Scenario: Testmail aus dem Selfservice

- **WHEN** `./mintfv.sh test-email <adresse>` ausgeführt wird
- **THEN** wird die Mail vom Relay angenommen und über den Smarthost mit Zertifikatsprüfung zugestellt

#### Scenario: Fremder Dienst darf nicht senden

- **WHEN** ein Anwendungscontainer ohne Mail-Netz-Mitgliedschaft (z. B. `selfservice` nach Entfernen aus `mail` oder `decap-cms`) `smtp-relay:8025` erreichen will
- **THEN** schlägt die Namensauflösung fehl

### Requirement: Internetzugang nur über Egress

Nur `certbot` und `smtp-relay` SHALL Zugang zum Egress-Netz und damit ins Internet haben. `data`, `mqtt`, `mail` und `mcp` SHALL als interne Netze (`internal: true`) ohne Internetzugang betrieben werden.

#### Scenario: Interne Netze ohne Internet

- **WHEN** aus einem Container, der nur an einem internen Netz hängt, eine externe Adresse aufgelöst oder erreicht wird
- **THEN** schlägt der Verbindungsaufbau fehl

#### Scenario: Certbot erneuert Zertifikate

- **WHEN** der Certbot-Zyklus läuft
- **THEN** kann er die Let's-Encrypt-Endpunkte über `egress` erreichen

### Requirement: Dienste ohne Netzbedarf laufen ohne Netz

`certbot-init`, `mosquitto-admin` und `mosquitto-reload` SHALL mit `network_mode: none` betrieben werden, da sie nur Dateien bzw. Signale verarbeiten.

#### Scenario: Reload-Sidecar ohne Netz

- **WHEN** der Stack läuft
- **THEN** hat `mosquitto-reload` keine Netzwerk-Schnittstelle außer `lo` und sendet `SIGHUP` weiterhin per geteiltem PID-Namespace

### Requirement: Feste, überschneidungsfreie Subnetze

Jedes Netz SHALL ein explizit definiertes IPv4-Subnetz besitzen; die Subnetze SHALL sich nicht überschneiden und `mintfv-network` SHALL sein bestehendes Subnetz `172.20.0.0/16` behalten.

#### Scenario: Keine Subnetz-Kollision

- **WHEN** `docker compose config` ausgewertet wird
- **THEN** hat jedes Netz genau eine `ipam`-Konfiguration und keine zwei Netze dasselbe Subnetz

### Requirement: Bestehende Betriebsfunktionen bleiben erhalten

Nach der Segmentierung SHALL `./mintfv.sh stop` und `./mintfv.sh start` den Stack vollständig wieder hochfahren, alle Dienste SHALL `running`/`healthy` sein und `./tests/mqtt-acl-smoke.sh` SHALL `SMOKE_OK` melden.

#### Scenario: Volltest nach Umsetzung

- **WHEN** `./mintfv.sh stop` und anschließend `./mintfv.sh start` ausgeführt werden
- **THEN** sind alle Dienste wieder betriebsbereit und die Endpunkt-Checks (Selfservice-Health, Grafana-Health, MQTT-TLS) erfolgreich

#### Scenario: ACL-Smoke

- **WHEN** `./tests/mqtt-acl-smoke.sh` nach der Umsetzung läuft
- **THEN** endet es mit `SMOKE_OK`
