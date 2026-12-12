# ci-quality-gates Specification

## Purpose

Diese Capability beschreibt, welche automatisierten Prüfungen ein Push oder Pull Request auf dem Entwicklungsbranch bestehen muss, damit regressionsfähige Änderungen nicht unbemerkt in den Branch gelangen.

## Requirements

### Requirement: Unit-Tests laufen bei jedem Push und Pull Request

Die CI SHALL die Unit-Tests des Selfservice bei jedem Push und bei jedem Pull Request auf `refactorPED` ausführen. Ein Fehlschlag der Unit-Tests SHALL den CI-Lauf als fehlgeschlagen markieren.

#### Scenario: Push löst Unit-Tests aus

- **WHEN** ein Push auf `refactorPED` erfolgt
- **THEN** führt die CI die Unit-Tests des Selfservice aus und meldet deren Ergebnis

#### Scenario: Pull Request löst Unit-Tests aus

- **WHEN** ein Pull Request auf `refactorPED` geöffnet oder aktualisiert wird
- **THEN** führt die CI die Unit-Tests des Selfservice aus

#### Scenario: Fehlgeschlagener Test macht CI rot

- **WHEN** mindestens ein Unit-Test fehlschlägt
- **THEN** ist der CI-Lauf fehlgeschlagen

### Requirement: Unit-Tests verwenden dieselbe Python-Version wie der Lint-Job

Der Unit-Test-Job SHALL dieselbe Python-Version wie der bestehende Lint-Job verwenden. Eine Änderung der Python-Version SHALL beide Jobs gemeinsam betreffen.

#### Scenario: Versionen stimmen überein

- **WHEN** die Workflow-Datei der CI geprüft wird
- **THEN** verwenden der Lint-Job und der Unit-Test-Job dieselbe Python-Version

#### Scenario: Umstellung betrifft beide Jobs

- **WHEN** die CI auf eine andere Python-Version umgestellt wird
- **THEN** sind Lint- und Unit-Test-Job beide auf die neue Version gesetzt

### Requirement: Unit-Tests sind lokal reproduzierbar

Die Dokumentation SHALL einen Befehl enthalten, mit dem die Unit-Tests lokal mit derselben Konfiguration wie in der CI ausgeführt werden können. Der Befehl SHALL ohne zusätzliche Secrets oder Dienste funktionieren.

#### Scenario: Lokaler Lauf entspricht der CI

- **WHEN** der dokumentierte Befehl im Repo ausgeführt wird
- **THEN** werden dieselben Unit-Tests wie in der CI ausgeführt und bestanden

#### Scenario: Keine externen Voraussetzungen

- **WHEN** die Unit-Tests lokal ausgeführt werden
- **THEN** sind keine GitHub-Secrets, keine Datenbank und keine laufenden Dienste erforderlich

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

### Requirement: CI prüft die Synchronität der Vendor-Dateien

Die CI SHALL in `selfservice/frontend` `npm ci` und den Vendor-Sync ausführen und anschließend mit `git diff --exit-code` prüfen, dass keine Abweichung zwischen Manifest, Lockfile und `selfservice/app/static/vendor/` besteht.

#### Scenario: Synchroner Stand

- **WHEN** Manifest, Lockfile und Vendor-Dateien zueinander passen
- **THEN** ist der CI-Job `vendor-assets` erfolgreich

#### Scenario: Veraltete Vendor-Dateien

- **WHEN** ein Pull Request das Manifest oder Lockfile ändert, aber die Vendor-Dateien nicht nachgezogen wurden
- **THEN** schlägt der CI-Job `vendor-assets` fehl

### Requirement: Dependabot aktualisiert die Frontend-Abhängigkeiten wöchentlich

Die Dependabot-Konfiguration SHALL für `/selfservice/frontend` den npm-Ökosystem-Check wöchentlich ausführen. Bei einer neuen Version von `bootstrap` oder `bootstrap-icons` SHALL Dependabot einen Pull Request öffnen.

#### Scenario: Neue Bootstrap-Version

- **WHEN** Dependabot eine neuere Bootstrap-Version findet
- **THEN** öffnet es einen Pull Request, der `package.json` und `package-lock.json` aktualisiert

#### Scenario: Keine Änderung

- **WHEN** keine der beiden Abhängigkeiten aktualisiert werden muss
- **THEN** öffnet Dependabot keinen Pull Request
