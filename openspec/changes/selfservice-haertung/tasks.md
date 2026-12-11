# Tasks

## 1. Vorbereitung

- [ ] 1.1 Baseline der Selfservice-Tests lokal erfassen (Verifikation: `cd selfservice && python -m pytest` ohne Fehler).

## 2. MQTT-Zugangsdaten

- [ ] 2.1 `mqtt/service.py`: Read-Modify-Write für Passwd und ACL unter einem einzigen `LOCK_EX` umbauen, inklusive Anlegen fehlender Dateien (Verifikation: alle bestehenden Unit-Tests zu `mqtt/service.py` weiter grün).
- [ ] 2.2 Unit-Test für parallele Änderungen ergänzen (Verifikation: Test mit mehreren Threads/Workern lässt keine Einträge verloren gehen).
- [ ] 2.3 `mqtt/routes.py`: Rückgabewert von `change_mqtt_password` auswerten und bei `False` Fehlermeldung statt Credentials anzeigen (Verifikation: Unit-Test für unbekannten Account zeigt keinen Erfolg).

## 3. Konto-Sicherheit

- [ ] 3.1 `auth/routes.py`: `IntegrityError` bei Registrierung abfangen, `rollback()` und Formularfehler am E-Mail-Feld (Verifikation: Test mit doppelter E-Mail liefert Formularfehler statt 500).
- [ ] 3.2 `auth/email.py`: `display_name` mit `html.escape()` in beide HTML-Mails einbetten (Verifikation: Test mit Markup im Anzeigenamen prüft escaped Ausgabe).
- [ ] 3.3 `auth/forms.py`: `Length(min=12)` in Registrierung, Reset und Passwortänderung setzen (Verifikation: Tests für 11 Zeichen abgelehnt und 12 Zeichen akzeptiert).
- [ ] 3.4 Bestehende Playwright-/Unit-Tests auf die neue Mindestlänge prüfen und nötigenfalls anpassen (Verifikation: `python -m pytest` und die Suite `selfservice` gegen einen Test-Stack laufen durch).

## 4. Verifikation und Deploy

- [ ] 4.1 Lint, Typcheck und Tests ausführen (Verifikation: `ruff check selfservice`, `mypy --config-file selfservice/pyproject.toml selfservice`, `python -m pytest` ohne Fehler).
- [ ] 4.2 Auf mintfv ausrollen: Selfservice-Image neu bauen, Container neu starten, nginx-HUP (Verifikation: `/selfservice/health` 200, Login-/Registrierungsseite 200).
- [ ] 4.3 Smoke-Test und Endpunkt-Checks (Verifikation: `./tests/mqtt-acl-smoke.sh` → `SMOKE_OK`, MQTT-TLS verifiziert).
- [ ] 4.4 Doku-Code-Abgleich um einen Nachtrag ergänzen (Verifikation: Datum, Maßnahmen und Verifikation dokumentiert).
