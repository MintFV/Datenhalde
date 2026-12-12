# selfservice-frontend-assets Specification

## Purpose

Diese Capability beschreibt, wie der Selfservice seine Frontend-Abhängigkeiten (Bootstrap, Icons) unter der strikten Content-Security-Policy der nginx-Auslieferung bereitstellt.

## Requirements

### Requirement: Frontend-Abhängigkeiten werden same-origin ausgeliefert

Der Selfservice SHALL Bootstrap-CSS, Bootstrap-JS und Bootstrap-Icons einschließlich der zugehörigen Font-Dateien aus dem eigenen Static-Verzeichnis ausliefern. Die Templates SHALL keine CDN-URLs für diese Assets enthalten.

#### Scenario: Seite enthält keine CDN-Referenz

- **WHEN** eine Selfservice-Seite ausgeliefert wird
- **THEN** enthält das HTML keine Referenz auf `cdn.jsdelivr.net` und verweist stattdessen auf `/selfservice/static/vendor/…`

#### Scenario: Vendor-Dateien sind erreichbar

- **WHEN** der Browser das Bootstrap-CSS, das Icon-CSS, das Bootstrap-JS-Bundle oder den Icon-Font anfordert
- **THEN** antwortet der Selfservice mit HTTP 200 aus dem eigenen Static-Verzeichnis

### Requirement: Die strikte CSP bleibt unverändert

Die Auslieferung SHALL ohne Ausnahme für externe CDNs in der Content-Security-Policy auskommen. `style-src 'self'` und `script-src 'self'` SHALL für den Selfservice erhalten bleiben.

#### Scenario: Keine CSP-Ausnahme für den CDN

- **WHEN** die CSP des Selfservice geprüft wird
- **THEN** enthält sie keine Freigabe für `cdn.jsdelivr.net` oder andere externe Style-/Script-Quellen

### Requirement: Kernfarben funktionieren auch ohne Bootstrap-CSS

Navbar-Brand, Navbar-Links und die Primärschaltfläche SHALL ihre Textfarbe explizit definieren, sodass weißer Text auf der grünen Aktionsfläche auch dann mindestens 4,5:1 erreicht, wenn Bootstrap-CSS nicht geladen wird.

#### Scenario: Bootstrap-CSS fehlt

- **WHEN** das Bootstrap-CSS nicht angewendet wird
- **THEN** bleiben Navbar-Text und Primärbutton-Beschriftung weiß auf dunkelgrün und damit kontrastreich

### Requirement: Same-origin-Auslieferung ist automatisiert geprüft

Ein Test SHALL prüfen, dass das HTML keine CDN-Referenz enthält, die Vendor-Dateien über den Selfservice erreichbar sind und der Icon-Font im Static-Verzeichnis vorhanden ist.

#### Scenario: Rückfall auf CDN

- **WHEN** ein Template wieder eine CDN-URL für Bootstrap oder Icons erhält
- **THEN** schlägt der Testlauf fehl

### Requirement: Vendor-Dateien stammen aus einem versionierten npm-Manifest

Die Dateien unter `selfservice/app/static/vendor/` SHALL aus `selfservice/frontend/package.json` und dem zugehörigen Lockfile erzeugt werden. Das Sync-Skript SHALL Bootstrap-CSS, Bootstrap-JS, Icon-CSS sowie WOFF und WOFF2 aus `node_modules` kopieren.

#### Scenario: Reproduzierbarer Sync

- **WHEN** `npm ci` und `npm run sync-vendor` in `selfservice/frontend` ausgeführt werden
- **THEN** entsprechen die Vendor-Dateien exakt den im Lockfile gepinnten Paketversionen

#### Scenario: Abweichende Vendor-Datei

- **WHEN** eine Vendor-Datei manuell verändert wird, ohne das Manifest zu ändern
- **THEN** zeigt `git diff` nach dem Sync die Abweichung und die CI schlägt fehl
