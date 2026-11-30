# Tasks

## 1. Sicherheit – Hardcoded Secrets entfernen

- [x] 1.1 `nodered/data/settings.js`: `credentialSecret` aus `process.env.NODE_RED_CREDENTIAL_SECRET` gelesen, mit fail-fast-Prüfung (Abbruch bei leerem Wert oder Platzhalter aus `env.example`); verifiziert per `node --check` und Lade-Test (leer/Platzhalter abgewiesen, gültiger 64-Hex-Wert akzeptiert)
- [x] 1.2 `selfservice/entrypoint.sh`: Validierung für `SELFSERVICE_SECRET_KEY` hinzugefügt (Abbruch wenn leer oder `"change-me-in-production"`)
- [x] 1.3 `selfservice/app/auth/routes.py` Zeile 151: Open-Redirect-Schutz verschärft und Unit-Test (`test_auth_redirect.py`) hinzugefügt – 2 Tests grün

## 2. Code-Bereinigung – Toten Code entfernen

- [x] 2.1 `passlib` aus `requirements.txt`, `requirements-dev.txt` (`types-passlib`) und `pyproject.toml` entfernt – `pip`, ruff, mypy grün
- [x] 2.2 `_generate_password()` (inkl. `import secrets`/`string`) aus `mqtt/routes.py` entfernt – keine Referenzen mehr
- [x] 2.3 `list_mqtt_users()` aus `mqtt/service.py` entfernt – keine Referenzen mehr

## 3. Dokumentations-Konsistenz – Topic-Schema vereinheitlichen

- [x] 3.1 `02_Architektur_Uebersicht.md`: `commands/` → `cmnd/`, InfluxDB v2 Buckets → `mintfv`/`sensors`, Diagramm-Label korrigiert
- [x] 3.2 `03_MQTT_Topic_Struktur.md`: `commands/esp01` → `cmnd/esp01`, Status-Banner hinzugefügt
- [x] 3.3 `manage_mqtt_users.sh`: `commands/` → `cmnd/`, `bash -n` OK
- [x] 3.4 `03_MQTT_Topic_Struktur.md`: `nodered`-Rolle, `topic_for()`, Fail-Closed dokumentiert

## 4. Dokumentations-Konsistenz – InfluxDB-Schema korrigieren

- [x] 4.1 `04_InfluxDB_Schema.md`: `measurement: umweltbox` → `sensors`, Geo-/Einheiten-Felder als ZIELBILD markiert
- [x] 4.2 Hinweis ergänzt, dass Node-RED nur `value` schreibt

## 5. Shell-Skript-Qualität (shellcheck)

- [x] 5.1 `shellcheck` auf alle Shell-Skripte ausgeführt (SC2155/SC2162/SC2034/SC2086 behoben) – 0 Findings
- [x] 5.2 Pre-Commit-Hook `.githooks/pre-commit` eingerichtet, `core.hooksPath` gesetzt
- [x] 5.3 Agent-Anweisung in `AGENTS.md` ergänzt (shellcheck nach Shell-Änderungen)

## 6. Verifikation

- [x] 6.1 `ruff check selfservice` – All checks passed
- [x] 6.2 `mypy --config-file selfservice/pyproject.toml selfservice` – Success, 27 source files
- [x] 6.3 `cd selfservice && python -m pytest` – 46 passed
- [x] 6.4 `bash -n manage_mqtt_users.sh` – OK

## Workflow follow-up

- Archive the change after the project's review requirements are satisfied.
- Verify the archived result.