# stack-lifecycle Specification

## Purpose

Diese Capability beschreibt das Verhalten der Betriebsbefehle zum Stoppen, Starten und Neuerstellen des Docker-Compose-Stacks, insbesondere Health-Warten, Fehlerbehandlung und die Startreihenfolge von nginx gegenüber seinen Upstreams.

## Requirements

### Requirement: Stop erhält den Stack

`mintfv.sh stop` SHALL die Container des Compose-Projekts stoppen, ohne Container, das Netzwerk oder Volumes zu entfernen.

#### Scenario: Stop lässt Container bestehen

- **WHEN** `mintfv.sh stop` erfolgreich ausgeführt wurde
- **THEN** zeigt `docker compose ps -a` die Dienste im Status `Exited` und das Compose-Netzwerk bleibt vorhanden

### Requirement: Start wartet auf den betriebsbereiten Zustand

`mintfv.sh start` SHALL erst nach dem Erreichen von `running` oder `healthy` aller Dienste erfolgreich zurückkehren; der einmalig ausgeführte `certbot-init` gilt mit Exit-Code 0 als betriebsbereit.

#### Scenario: Alle Dienste werden healthy

- **WHEN** `mintfv.sh start` ausgeführt wird und alle Healthchecks innerhalb des Timeouts erfolgreich sind
- **THEN** endet das Skript mit Erfolg und zeigt keinen Dienst mehr im Status `starting`

#### Scenario: Start gibt bei healthlosen Diensten zurück

- **WHEN** ein Dienst keinen Healthcheck definiert und läuft
- **THEN** zählt dieser Dienst als betriebsbereit und blockiert den Start nicht

### Requirement: Start meldet Fehler sichtbar

`mintfv.sh start` SHALL bei nicht rechtzeitig betriebsbereiten Diensten mit einem Fehler enden und Status sowie die letzten Logs der betroffenen Dienste ausgeben.

#### Scenario: Dienst bleibt im Startzustand

- **WHEN** ein Dienst nach Ablauf des Timeouts nicht `running`/`healthy` ist
- **THEN** gibt das Skript eine Fehlermeldung mit dem dienstbezogenen Status und den letzten Logs aus und endet nicht mit Erfolg

### Requirement: nginx startet nach seinen Upstreams

Der Stack SHALL nginx erst starten, nachdem alle von nginx proxied Dienste gestartet sind.

#### Scenario: Start nach compose stop

- **WHEN** der Stack mit `docker compose stop` gestoppt und anschließend wieder gestartet wird
- **THEN** startet nginx nicht vor `selfservice`, `grafana`, `nodered`, `influxdb` und `decap-cms` und meldet nicht `host not found in upstream`

### Requirement: Recreate übernimmt Konfigurationsänderungen

`mintfv.sh recreate` SHALL die Container mit `docker compose up -d` neu erstellen und nginx anschließend per `HUP` neu laden.

#### Scenario: Compose-Änderung wird aktiv

- **WHEN** `mintfv.sh recreate` nach einer Änderung an `docker-compose.yaml` ausgeführt wird
- **THEN** werden die Container mit der neuen Konfiguration erstellt und nginx nutzt die aktuellen Upstream-Adressen

### Requirement: Restart nutzt dieselbe Prüfung wie Start

`mintfv.sh restart` SHALL nach dem Neustart dieselbe Health-Prüfung und Fehlerbehandlung wie `mintfv.sh start` anwenden.

#### Scenario: Restart bleibt healthy

- **WHEN** `mintfv.sh restart` ausgeführt wird
- **THEN** kehrt das Skript erst nach `running`/`healthy` aller Dienste erfolgreich zurück
