# Tasks

## 1. Vendor-Dateien und Templates

- [x] 1.1 Bootstrap 5.3.3 (CSS, JS-Bundle) und Bootstrap Icons 1.11.3 (CSS, WOFF, WOFF2) unter `selfservice/app/static/vendor/` ablegen; Verifikation: alle fünf Dateien sind vorhanden und nicht leer.
- [x] 1.2 In `selfservice/app/templates/base.html` die CDN-Referenzen durch `url_for('static', …)`-Pfade ersetzen und `integrity`/`crossorigin` entfernen; Verifikation: `grep cdn.jsdelivr.net` findet nichts mehr im Template.

## 2. Kontrast-Fallback

- [x] 2.1 In `selfservice/app/static/css/style.css` für `.navbar-brand`, `.navbar .nav-link` und `.btn-primary` explizit weiße Textfarbe setzen; Verifikation: die Regeln enthalten `color: #fff`.
- [x] 2.2 Prüfen, dass der Icon-Font über die relative `fonts/`-Referenz des Icon-CSS erreichbar ist; Verifikation: der Static-Pfad `vendor/bootstrap-icons/fonts/bootstrap-icons.woff2` ist über den Testclient abrufbar.

## 3. Dauerhafte Absicherung

- [x] 3.1 In `selfservice/tests/test_accessibility.py` einen Test ergänzen, der keine CDN-Referenz im HTML, HTTP 200 für Bootstrap-CSS, Icon-CSS und JS-Bundle sowie die Existenz des Icon-Fonts prüft; Verifikation: der Test ist grün und schlägt bei einer wieder eingefügten CDN-URL fehl.

## 4. Abschluss

- [x] 4.1 `ruff check selfservice`, `mypy --config-file selfservice/pyproject.toml selfservice` und `cd selfservice && python -m pytest` ausführen; Verifikation: alle drei Läufe sind sauber.
- [x] 4.2 `openspec validate selfservice-assets-selfhosted --strict` ausführen, den Change archivieren und mit einer einzeiligen Zusammenfassung committen; Push erfolgt durch den Benutzer.

## Workflow follow-up

Nach dem Push durch den Benutzer auf `mintfv` deployen und prüfen, dass die Anmeldeseite Bootstrap-CSS sowie Icons same-origin lädt und die CSP unverändert bleibt (`curl` auf die Vendor-Pfade liefert HTTP 200, der CSP-Header enthält weiterhin `style-src 'self'`).
