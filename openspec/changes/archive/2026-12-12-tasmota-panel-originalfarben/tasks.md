# Tasks

## 1. Tasmota-Panel

- [x] 1.1 In `selfservice/app/static/css/style.css` `--c_btn`, `--c_btnhvr`, `--c_btnsv` und `--c_btnsvhvr` auf die Originalwerte `#1fa3ec`, `#0e70a4`, `#47c266` und `#5aaf6f` zurücksetzen; Verifikation: `grep` zeigt exakt diese Werte.
- [x] 1.2 In `selfservice/tests/test_accessibility.py` die Kontrastprüfung des Tasmota-Panels durch eine Prüfung der fünf exakten Originalfarben ersetzen; Verifikation: `cd selfservice && python -m pytest tests/test_accessibility.py` ist grün und schlägt bei einem geänderten Panel-Token fehl.

## 2. Abschluss

- [x] 2.1 `ruff check selfservice`, `mypy --config-file selfservice/pyproject.toml selfservice` und `cd selfservice && python -m pytest` ausführen; Verifikation: alle drei Läufe sind sauber.
- [x] 2.2 `openspec validate tasmota-panel-originalfarben --strict` ausführen, den Change archivieren und mit einer einzeiligen Zusammenfassung committen; Push erfolgt durch den Benutzer.
