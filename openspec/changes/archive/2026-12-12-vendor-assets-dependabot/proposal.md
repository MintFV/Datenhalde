# Proposal

## Why

Die Bootstrap- und Icon-Dateien liegen eingecheckt unter `selfservice/app/static/vendor/`, sind aber an keine versionierte Abhängigkeitsquelle gebunden. Dadurch bleiben Sicherheits- und Fehlerupdates unbemerkt aus, und es gibt keinen automatisierten Vorschlag für neue Versionen.

## What Changes

- Neues npm-Manifest `selfservice/frontend/package.json` mit gepinnten Versionen für `bootstrap` und `bootstrap-icons` sowie Lockfile.
- Sync-Skript `selfservice/frontend/sync-vendor.mjs`, das die Vendor-Dateien reproduzierbar aus `node_modules` erzeugt.
- Dependabot-Eintrag für `/selfservice/frontend` mit wöchentlichem npm-Check; Dependabot öffnet bei neuen Versionen einen PR.
- Neuer CI-Job `vendor-assets`, der `npm ci`, den Sync und `git diff --exit-code` ausführt: Ein Dependabot-PR mit veralteten Vendor-Dateien wird rot, bis der Sync nachgezogen ist.
- `node_modules/` wird gitignoriert.

## Capabilities

### Modified Capabilities

- `selfservice-frontend-assets`: Vendor-Dateien werden aus einem versionierten npm-Manifest erzeugt.
- `ci-quality-gates`: CI prüft die Synchronität der Vendor-Dateien; Dependabot aktualisiert die Frontend-Abhängigkeiten wöchentlich.

## Impact

Betroffen sind `.github/dependabot.yml`, `.github/workflows/ci.yml`, `.gitignore`, neue Dateien unter `selfservice/frontend/` sowie die OpenSpec-Artefakte. Keine Änderung an Laufzeitcode, nginx, CSP oder Containern.
