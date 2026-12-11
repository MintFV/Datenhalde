# Design

## Context

Der Selfservice läuft mit zwei Gunicorn-Workern. `mqtt/service.py` liest `mosquitto.passwd` und `mosquitto.acl` aktuell mit `LOCK_SH`, gibt den Lock frei und öffnet die Datei danach erneut mit `LOCK_EX` zum Schreiben. Dazwischen kann ein zweiter Worker schreiben. Die Formulare nutzen WTForms-Validatoren; die Mails werden als HTML über Flask-Mailman versendet.

## Goals / Non-Goals

**Goals:**
- Kein verlorenes oder teilweises Update der Mosquitto-Dateien bei parallelen Workern.
- Formularfehler statt 500 bei doppelter Registrierung.
- Keine HTML-Injektion über `display_name` in Mails.
- Einheitliche Mindestlänge von 12 Zeichen für Benutzerpasswörter.
- Ehrliche Erfolgsmeldung bei MQTT-Passwortänderungen.

**Non-Goals:**
- Änderung der ACL-Regeln, Topics oder des Datenbankschemas.
- Änderung der Tasmota-Backlog-Regeln für MQTT-Passwörter.
- Zwangweises Ändern bereits bestehender kurzer Passwörter.
- Session-Invalidierung nach Passwortwechsel.

## Decisions

### Ein Lock pro Operation

`create_mqtt_user`, `delete_mqtt_user`, `add_acl_rules` und `remove_acl_rules` öffnen die Zieldatei einmal mit `r+` (bzw. `a+` bei nicht vorhandener Datei) und halten `LOCK_EX` über Lesen, Ändern, Schreiben und `truncate`. Damit entfällt die `LOCK_SH`-Lesehilfe vollständig.

**Alternative:** separate Lock-Datei – verworfen, weil zusätzliche Datei und weitere Rechtefrage. **Alternative:** `os.replace` auf Tempdatei – verworfen, weil die Datei-Inode für Mosquitto/HUP-Reload stabil bleiben soll.

### Integritätsfehler im Formular abfangen

`db.session.commit()` in `register()` wird in `try/except IntegrityError` gewrappt; bei Konflikt `rollback()`, Flash-Fehler am E-Mail-Feld, erneutes Rendern des Formulars. Ein Vorab-Check bleibt zusätzlich bestehen (Race-Fall wird dadurch abgedeckt).

### HTML-Escaping in Mails

`html.escape(user.display_name)` vor der Einbettung in den HTML-Body. Die Tokens und URL werden nicht escaped, weil sie aus `itsdangerous` bzw. `url_for` stammen.

### Passwortlänge

`Length(min=12)` in `RegistrationForm`, `ResetPasswordForm` und `ChangePasswordForm`. MQTT-Passwörter behalten `min=8` wegen Tasmota-Backlog und Gerätekompatibilität.

### Rückgabewert der Passwortänderung

`change_mqtt_password()` liefert bereits `bool`; `mqtt/routes.py` SHALL den Wert auswerten und bei `False` einen Fehler statt der Credentials-Anzeige rendern.

## Risks / Trade-offs

- [Längere kritische Abschnitte] → Schreibzugriffe auf kleine Dateien, Akzeptanz für korrekte Daten.
- [Bestehende kurze Passwörter bleiben gültig] → bewusst; erzwungener Reset wäre ein separater Change.
- [Playwright-Tests mit kurzen Passwörtern] → Tests prüfen Login/Formulare; Passwortwerte bei Bedarf anpassen.
- [Provisionsfehler nach halbem Schema] → `db.session.rollback()` bleibt erhalten; Mosquitto-Datei wird unter Lock geschrieben.

## Migration Plan

Keine Datenmigration. Nach dem Deploy: Unit-Tests, `ruff`/`mypy`, Image neu bauen, Selfservice neu starten, nginx-HUP, Endpunkte prüfen, Smoke-Test.
