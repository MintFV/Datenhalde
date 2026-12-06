# stack-lifecycle-verification Specification

## Purpose

Diese Capability beschreibt, wie die Szenarien der Stack-Lifecycle automatisch und reproduzierbar verifiziert werden — ohne echte Secrets und ohne den produktiven Containerbestand zu verändern.

## Requirements

### Requirement: Verifikation ist automatisch ausführbar

Die Verifikation SHALL als einzelnes ausführbares Skript alle Szenarien der Capability `stack-lifecycle` prüfen und bei Erfolg mit Exit-Code 0 enden.

#### Scenario: Alle Szenarien bestehen

- **WHEN** das Testskript auf einem Host mit Docker ausgeführt wird
- **THEN** prüft es Recreate, Stop, Start, Status und den Fehlerfall und endet mit Exit-Code 0

### Requirement: Verifikation nutzt keine produktive .env

Das Testskript SHALL ausschließlich eine versionierte Testdatei mit Dummy-Werten verwenden und darf die produktive `.env` nicht lesen.

#### Scenario: Keine .env vorhanden

- **WHEN** das Testskript in einem Checkout ohne `.env` ausgeführt wird
- **THEN** läuft es erfolgreich mit den Werten aus `tests/.testenv` und enthält keine echten Geheimnisse

#### Scenario: Env-File ist überschreibbar

- **WHEN** `MINTFV_ENV_FILE` auf eine Testdatei gesetzt wird
- **THEN** verwendet `mintfv.sh` diese Datei statt `.env`

### Requirement: Verifikation ist hostunabhängig

Das Testskript SHALL auf macOS und AlmaLinux mit denselben Befehlen und ohne host-spezifische Werkzeuge ausführbar sein.

#### Scenario: Gleicher Aufruf auf beiden Hosts

- **WHEN** das Skript lokal auf dem Mac und anschließend auf `mintfv.peddy.net` aufgerufen wird
- **THEN** liefert es in beiden Umgebungen dasselbe Ergebnis ohne Anpassung von Pfaden oder Compose-Projektnamen

### Requirement: Verifikation prüft die Startreihenfolge statisch

Das Testskript SHALL die `depends_on`-Reihenfolge von nginx gegenüber `selfservice`, `grafana`, `nodered`, `influxdb` und `decap-cms` in `docker-compose.yaml` prüfen.

#### Scenario: Abhängigkeit fehlt

- **WHEN** eine der Upstream-Abhängigkeiten aus `docker-compose.yaml` entfernt wird
- **THEN** bricht das Testskript mit einer benennbaren Fehlermeldung ab

### Requirement: Fehler sind benennbar

Das Testskript SHALL bei jedem fehlgeschlagenen Szenario den Namen des Szenarios ausgeben und mit einem von 0 verschiedenen Exit-Code enden.

#### Scenario: Simulierter Fehlerfall

- **WHEN** ein geprüfter Dienst nicht betriebsbereit wird
- **THEN** nennt die Ausgabe das betroffene Szenario und der Exit-Code ist ungleich 0

### Requirement: Konfiguration ist selbsterklärend dokumentiert

Der konfigurierbare `HEALTH_WAIT_TIMEOUT` SHALL in `env.example` und in der `show_usage`-Hilfe von `mintfv.sh` erklärt sein; eine separate Dokumentationsdatei SHALL nicht nötig sein.

#### Scenario: Dokumentation auffindbar

- **WHEN** nach `HEALTH_WAIT_TIMEOUT` in `env.example` und in der Skripthilfe gesucht wird
- **THEN** ist der Zweck der Variable in beiden Dateien verständlich beschrieben
