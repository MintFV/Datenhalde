# Spec Delta

## Purpose

Ergänzt die Absicherung und automatische Aktualisierung der eingecheckten Frontend-Abhängigkeiten.

## ADDED Requirements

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
