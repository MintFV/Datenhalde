# Proposal

## Why

Auf der Anmeldeseite erscheinen der Navbar-Text blau und die Anmelden-Schaltfläche schwarz auf dunkelgrünem Grund. Ursache ist die strikte Content-Security-Policy der nginx-Auslieferung (`style-src 'self'`, `script-src 'self'`): Bootstrap-CSS, Bootstrap-Icons und Bootstrap-JS werden von `cdn.jsdelivr.net` geladen und deshalb vom Browser blockiert. Ohne Bootstrap fehlen die weißen Textfarben auf Navbar und Primärbutton; es bleiben die Browser-Standardfarben (Blau `#0000ee` mit 1,19:1 bzw. Schwarz mit 2,67:1 auf `#1b5e20`).

## What Changes

- Bootstrap 5.3.3 (CSS, JS-Bundle) und Bootstrap Icons 1.11.3 (CSS, WOFF/WOFF2) werden unter `selfservice/app/static/vendor/` eingecheckt und same-origin ausgeliefert.
- `base.html` referenziert keine CDN-URLs mehr; die `integrity`-/`crossorigin`-Attribute entfallen, weil die Dateien aus dem eigenen Image kommen.
- Die strikte CSP bleibt unverändert; es wird keine Ausnahme für den CDN ergänzt.
- Navbar-Text, Navbar-Brand und Primärbutton erhalten explizite weiße Textfarben als Fallback, damit der Kontrast auch bei fehlendem Bootstrap-CSS erhalten bleibt.
- Ein Test prüft, dass die Seite keine CDN-Referenzen enthält, die Vendor-Dateien ausgeliefert werden und der Icon-Font vorhanden ist.

## Capabilities

### New Capabilities

- `selfservice-frontend-assets`: Same-origin-Auslieferung der Frontend-Abhängigkeiten des Selfservice unter der bestehenden CSP.

## Impact

Betroffen sind `selfservice/app/templates/base.html`, `selfservice/app/static/css/style.css`, neue Vendor-Dateien unter `selfservice/app/static/vendor/` und `selfservice/tests/test_accessibility.py`. Keine Änderung an nginx-Konfiguration, CSP oder Container-Sicherheit.
