# Tasks

## 1. Manifest und Sync

- [x] 1.1 `selfservice/frontend/package.json` mit gepinnten Versionen für `bootstrap` und `bootstrap-icons` sowie `package-lock.json` anlegen; Verifikation: `npm ci` läuft sauber durch.
- [x] 1.2 `selfservice/frontend/sync-vendor.mjs` implementieren, das die fünf Vendor-Dateien aus `node_modules` kopiert; Verifikation: `npm run sync-vendor` erzeugt keinen Diff gegenüber dem eingecheckten `vendor/`-Stand.
- [x] 1.3 `node_modules/` in `.gitignore` aufnehmen; Verifikation: `git status` zeigt keine `node_modules`-Einträge.

## 2. Automatisierung

- [x] 2.1 In `.github/dependabot.yml` den npm-Check für `/selfservice/frontend` wöchentlich eintragen; Verifikation: die Datei enthält den neuen Eintrag.
- [x] 2.2 In `.github/workflows/ci.yml` den Job `vendor-assets` mit `npm ci`, Sync und `git diff --exit-code` ergänzen; Verifikation: der YAML-Aufbau ist gültig und der Job nutzt dieselbe Node-Version wie der bestehende Node-Job.

## 3. Dokumentation und Abschluss

- [x] 3.1 In `selfservice/README.md` den Sync-Befehl und den Dependabot-Ablauf dokumentieren; Verifikation: die Befehle sind kopierbar und entsprechen den Skripten.
- [x] 3.2 `ruff check selfservice`, `mypy --config-file selfservice/pyproject.toml selfservice`, `cd selfservice && python -m pytest` sowie `openspec validate vendor-assets-dependabot --strict` ausführen; Verifikation: alle Läufe sind sauber.
- [x] 3.3 Den Change archivieren und mit einer einzeiligen Zusammenfassung committen; Push erfolgt durch den Benutzer.
