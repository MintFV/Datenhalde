# Proposal

## Why

Der Selfservice verwaltet MQTT-Zugangsdaten direkt in `mosquitto.passwd` und `mosquitto.acl`. Der aktuelle Read-Modify-Write-Zyklus nutzt zwei getrennte Locks; mit zwei Gunicorn-Workern können gleichzeitige Änderungen verloren gehen oder Dateien inkonsistent werden. Zudem erzeugt eine doppelte Registrierung einen 500-Fehler, wird `display_name` unescaped in HTML-Mails eingebaut und meldet die Passwortänderung für MQTT-Accounts auch dann Erfolg, wenn der User nicht existiert.

## What Changes

- Ein einziger exklusiver `flock` über den gesamten Read-Modify-Write-Zyklus für Passwd- und ACL-Dateien.
- `change_mqtt_password` gibt den tatsächlichen Erfolg zurück;die Route meldet nur bei Erfolg Erfolg.
- Registrierung fängt `IntegrityError` ab und zeigt einen Formularfehler statt 500.
- `display_name` wird vor der Einbettung in HTML-E-Mails escaped.
- Mindestlänge für Benutzerpasswörter (Registrierung, Reset, Änderung) wird von 8 auf 12 Zeichen erhöht.
- Die E2E-Tests werden auf die geänderten Formularvalidierungen angepasst.

## Capabilities

### New Capabilities

- `mqtt-credential-files`: Atomare, verlässliche Aktualisierung der Mosquitto-Passwd- und ACL-Dateien inklusive Erfolgsmeldung.
- `selfservice-account-security`: Validierung und Ausgabe von Kontodaten bei Registrierung, Passwortänderung und E-Mail-Versand.

### Modified Capabilities

<!-- Keine bestehenden Anforderungen ändern sich; selfservice-deployment bleibt unverändert. -->

## Impact

- `selfservice/app/mqtt/service.py`, `selfservice/app/mqtt/routes.py`
- `selfservice/app/auth/routes.py`, `selfservice/app/auth/forms.py`, `selfservice/app/auth/email.py`
- `selfservice/tests/` (Unit- und Playwright-Tests)
- Nicht betroffen: ACL-Inhalte selbst, Topics, Datenbank-Schema, Mosquitto-Konfiguration.
