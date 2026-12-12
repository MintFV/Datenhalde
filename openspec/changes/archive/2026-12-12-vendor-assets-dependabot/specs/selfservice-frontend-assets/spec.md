# Spec Delta

## Purpose

Ergänzt die Herkunft und Aktualisierung der same-origin ausgelieferten Frontend-Assets.

## ADDED Requirements

### Requirement: Vendor-Dateien stammen aus einem versionierten npm-Manifest

Die Dateien unter `selfservice/app/static/vendor/` SHALL aus `selfservice/frontend/package.json` und dem zugehörigen Lockfile erzeugt werden. Das Sync-Skript SHALL Bootstrap-CSS, Bootstrap-JS, Icon-CSS sowie WOFF und WOFF2 aus `node_modules` kopieren.

#### Scenario: Reproduzierbarer Sync

- **WHEN** `npm ci` und `npm run sync-vendor` in `selfservice/frontend` ausgeführt werden
- **THEN** entsprechen die Vendor-Dateien exakt den im Lockfile gepinnten Paketversionen

#### Scenario: Abweichende Vendor-Datei

- **WHEN** eine Vendor-Datei manuell verändert wird, ohne das Manifest zu ändern
- **THEN** zeigt `git diff` nach dem Sync die Abweichung und die CI schlägt fehl
