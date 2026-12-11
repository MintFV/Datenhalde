# mqtt-credential-files Specification

## Purpose

Beschreibt, wie der Selfservice die Mosquitto-Zugangsdaten und ACL-Dateien konsistent und verlässlich aktualisiert und failures korrekt nach außen meldet.

## Requirements

### Requirement: Zugangsdaten werden atomar aktualisiert

Alle Änderungen an `mosquitto.passwd` und `mosquitto.acl` SHALL innerhalb eines einzigen exklusiven File-Locks über den kompletten Read-Modify-Write-Zyklus erfolgen. Ein Lesen SHALL nie außerhalb des Locks liegen, bevor geschrieben wird.

#### Scenario: Gleichzeitige Änderungen bleiben erhalten

- **WHEN** zwei Gunicorn-Worker gleichzeitig einen MQTT-Account anlegen oder Passwörter ändern
- **THEN** enthält die Passwd-Datei danach alle erwarteten Einträge und ist syntaktisch gültig

#### Scenario: Kein teilweise geschriebener Zustand

- **WHEN** während einer Änderung ein zweiter Prozess die Datei lesen will
- **THEN** sieht dieser Prozess entweder den alten oder den neuen vollständigen Inhalt

### Requirement: Erfolgsmeldungen entsprechen dem Ergebnis

`change_mqtt_password` SHALL einen Wahrheitswert zurückgeben, der angibt, ob der MQTT-User tatsächlich existierte und geändert wurde. Die Web-Route SHALL eine Erfolgsmeldung nur bei diesem Wahrheitswert anzeigen.

#### Scenario: Unbekannter MQTT-User

- **WHEN** für einen nicht in der Passwd-Datei vorhandenen Account eine Passwortänderung ausgelöst wird
- **THEN** zeigt die Oberfläche keine Erfolgsmeldung und meldet einen Fehler

#### Scenario: Vorhandener MQTT-User

- **WHEN** für einen vorhandenen Account eine Passwortänderung ausgelöst wird
- **THEN** wird das Passwort geändert, der Reload signalisiert und eine Erfolgsmeldung angezeigt
