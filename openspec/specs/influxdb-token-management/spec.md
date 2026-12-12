# influxdb-token-management Specification

## Purpose

Diese Capability beschreibt die Verwaltung der InfluxDB-Zugangstokens in diesem Projekt: zweckgebundene Tokens für Grafana, Node-RED und Setup/CLI, ihre unabhängige Rotation und den Umgang mit der Tatsache, dass InfluxDB 3 Core nur Admin-Tokens kennt.

## Requirements

### Requirement: Verbraucher erhalten zweckgebundene Tokens

Grafana SHALL seinen InfluxDB-Token ausschließlich aus `INFLUXDB_GRAFANA_TOKEN` beziehen. Node-RED SHALL seinen Token ausschließlich aus `INFLUXDB_NODERED_TOKEN` beziehen. Beide Variablen SHALL getrennt gesetzt und unabhängig voneinander rotierbar sein.

#### Scenario: Grafana nutzt seinen eigenen Token

- **WHEN** die Grafana-Datasource provisioniert wird
- **THEN** verwendet sie den Wert aus `INFLUXDB_GRAFANA_TOKEN` und keinen gemeinsamen Token

#### Scenario: Node-RED nutzt seinen eigenen Token

- **WHEN** ein Node-RED-Flow einen Schreibrequest an InfluxDB sendet
- **THEN** verwendet er den Wert aus `INFLUXDB_NODERED_TOKEN` und keinen gemeinsamen Token

#### Scenario: Getrennte Rotation

- **WHEN** `INFLUXDB_GRAFANA_TOKEN` rotiert wird
- **THEN** bleiben Node-RED-Schreibvorgänge mit dem unveränderten `INFLUXDB_NODERED_TOKEN` erfolgreich

### Requirement: Der Operator-Token bleibt der Verwaltung vorbehalten

Der Token aus `influxdb/tokens/admin.token` bzw. `INFLUXDB_TOKEN` SHALL nur für Initialisierung, CLI-Abfragen und Token-Verwaltung verwendet werden. Launch-Time-Dienste SHALL ihn nicht als Umgebungsvariable erhalten.

#### Scenario: Kein Dienst erhält den Operator-Token

- **WHEN** die Umgebungsvariablen von Grafana und Node-RED geprüft werden
- **THEN** enthalten sie weder `INFLUXDB_TOKEN` noch den Wert aus `admin.token`

#### Scenario: Verwaltung nutzt den Operator-Token

- **WHEN** ein benannter Token erzeugt oder gelöscht wird
- **THEN** authentifiziert sich die CLI mit dem Operator-Token aus `influxdb/tokens/admin.token`

### Requirement: Die Healthprüfung kommt ohne Token aus

`validate.sh` SHALL den InfluxDB-Healthcheck ohne Token und ohne `Authorization`-Header ausführen, indem es den internen Endpoint `localhost:8181/health` per `docker compose exec influxdb` aufruft. Es SHALL keinen Token aus `influxdb/tokens/admin.token` lesen.

#### Scenario: Healthcheck ohne Zugangsdaten

- **WHEN** `validate.sh` den internen InfluxDB-Health-Endpoint per `docker compose exec influxdb` aufruft
- **THEN** sendet es keinen `Authorization`-Header und meldet trotzdem einen erfolgreichen Healthcheck

#### Scenario: Kein Token-Dateizugriff im Validierungsskript

- **WHEN** `validate.sh` auf Token-Zugriffe geprüft wird
- **THEN** enthält es keinen Pfad zu `influxdb/tokens/admin.token`

### Requirement: Tokens können einzeln rotiert und widerrufen werden

Jeder zweckgebundene Token SHALL unter einem eigenen, festen Namen erzeugt und einzeln widerrufen werden können. Nach der Rotation SHALL der alte Token durch Widerruf ungültig werden, während die anderen Tokens weiterhin funktionieren.

#### Scenario: Rotation mit Widerruf

- **WHEN** ein neuer Token unter dem Namen des bisherigen `mintfv-grafana`-Tokens erzeugt, `.env` aktualisiert und der alte Token gelöscht wird
- **THEN** funktionieren Grafana-Abfragen mit dem neuen Token und der alte Token wird abgelehnt

#### Scenario: Andere Verbraucher bleiben unberührt

- **WHEN** nur der `mintfv-nodered`-Token rotiert wird
- **THEN** bleibt der Grafana-Token unverändert gültig

### Requirement: Token-Werte verlassen die lokale Umgebung nicht

Token-Werte SHALL ausschließlich in gitignorierten Dateien (`.env`, `influxdb/tokens/`) oder zur Laufzeit in Prozessumgebungen existieren. Sie SHALL nicht in Logs, Kommandos, OpenSpec-Artefakten oder Commits erscheinen.

#### Scenario: Keine Geheimnisse im Repository

- **WHEN** das Repository und die Change-Artefakte nach Token-Werten durchsucht werden
- **THEN** finden sich nur Variablennamen und Platzhalter, keine tatsächlichen Tokens

#### Scenario: Keine Geheimnisse in Logs

- **WHEN** Tokens erzeugt, rotiert oder gelöscht werden
- **THEN** geben die verwendeten Skripte und Befehle keine Token-Werte aus

### Requirement: Die Core-Grenze ist dokumentiert

Die Dokumentation SHALL ausdrücklich festhalten, dass InfluxDB 3 Core keine ressourcenbegrenzten Tokens unterstützt und die zweckgebundenen Tokens weiterhin volle Admin-Rechte besitzen. Die Trennung SHALL nicht als erzwungene Read-Only-/Write-Only-Berechtigung beschrieben werden.

#### Scenario: Einschränkung ist nachlesbar

- **WHEN** `influxdb/README.md` und der Abgleich-Nachtrag 18 gelesen werden
- **THEN** ist die Admin-Rechtigkeit der Tokens und die fehlende Core-Scope-Unterstützung explizit benannt

#### Scenario: Keine falsche Zusicherung

- **WHEN** Change-Artefakte und Dokumentation auf `read-only`-Token-Zusicherungen geprüft werden
- **THEN** wird keine erzwungene Rechtebegrenzung durch InfluxDB 3 Core behauptet
