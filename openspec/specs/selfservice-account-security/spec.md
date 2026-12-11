# selfservice-account-security Specification

## Purpose

Beschreibt die Validierung und sichere Ausgabe von Benutzerdaten bei Registrierung, Passwortänderung und E-Mail-Versand im Selfservice-Portal.

## Requirements

### Requirement: Doppelte Registrierung ist ein Formularfehler

Die Registrierung SHALL einen bereits vergebenen E-Mail-Eintrag als Formularfehler behandeln und SHALL nicht mit einem internen Serverfehler antworten.

#### Scenario: Zweite Registrierung derselben Adresse

- **WHEN** ein Benutzer sich mit einer bereits registrierten E-Mail-Adresse erneut registriert
- **THEN** zeigt das Formular einen Feldfehler und antwortet nicht mit HTTP 500

### Requirement: Benutzerdaten werden in E-Mails escaped

`display_name` SHALL vor dem Einbetten in HTML-E-Mails escaped werden, damit Markup aus Benutzereingaben nicht als HTML interpretiert wird.

#### Scenario: Anzeigename mit Markup

- **WHEN** ein Anzeigename HTML-Zeichen wie `<` oder `&` enthält und eine Verifikations- oder Reset-E-Mail erzeugt wird
- **THEN** enthält der HTML-Body die escaped Zeichen und keine ausführbaren Tags aus der Eingabe

### Requirement: Benutzerpasswörter haben eine Mindestlänge von zwölf Zeichen

Registrierung, Passwort-Reset und Passwortänderung SHALL ein Passwort mit mindestens zwölf Zeichen verlangen.

#### Scenario: Zu kurzes Passwort

- **WHEN** ein Benutzer bei Registrierung, Reset oder Änderung ein Passwort mit elf oder weniger Zeichen eingibt
- **THEN** weist das Formular das Passwort mit einer Fehlermeldung zurück

#### Scenario: Zulässiges Passwort

- **WHEN** ein Benutzer ein Passwort mit mindestens zwölf Zeichen eingibt
- **THEN** akzeptiert das Formular das Passwort und führt die Aktion aus
