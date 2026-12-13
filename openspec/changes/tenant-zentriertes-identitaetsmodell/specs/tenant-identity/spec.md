# Spec Delta

## Purpose

Beschreibt die globale Benutzeridentität, die Mitgliedschaften in Tenants mit ihren Rollen, Einladungen, Beitrittsanfragen und die Verantwortung des Tenant-Admins.

## ADDED Requirements

### Requirement: Der User ist eine globale Identität

Ein User SHALL unabhängig von einem Tenant existieren. Die E-Mail-Adresse SHALL der eindeutige Login-Identifier sein und case-insensitive verglichen werden; der Anzeigename SHALL frei wählbar und unabhängig von der E-Mail änderbar sein.

#### Scenario: E-Mail in anderer Schreibweise

- **WHEN** sich ein User mit einer bereits vergebenen E-Mail-Adresse in anderer Groß-/Kleinschreibung registriert
- **THEN** wird die Registrierung als Duplikat abgelehnt

#### Scenario: Anzeigename getrennt von der E-Mail

- **WHEN** ein User seinen Anzeigenamen ändert
- **THEN** bleibt die E-Mail als Login-Identifier unverändert

### Requirement: Ein User-Handle ist case-insensitive eindeutig

Ein optionaler User-Handle SHALL global eindeutig sein, unabhängig von Groß-/Kleinschreibung, und SHALL in der ursprünglich gewählten Schreibweise angezeigt werden. CamelCase SHALL erlaubt sein.

#### Scenario: Handle in anderer Schreibweise

- **WHEN** ein User den Handle `Peddy` wählt, obwohl `peddy` bereits vergeben ist
- **THEN** wird der Handle abgelehnt und der bestehende bleibt unverändert

### Requirement: Zugriff auf Tenants erfolgt über Mitgliedschaften

Ein User SHALL über eine Mitgliedschaft zu null oder mehr Tenants gehören. Pro Tenant SHALL genau eine Rolle gelten: `tenant-admin`, `member` oder `viewer`.

#### Scenario: Mehrfache Zugehörigkeit

- **WHEN** ein User Mitglied seines privaten Tenants und einer Schule ist
- **THEN** kann er in beiden Tenants unterschiedliche Rollen besitzen

#### Scenario: Keine Zugehörigkeit

- **WHEN** ein User ohne Mitgliedschaft einen fremden Tenant aufruft
- **THEN** wird der Zugriff verweigert

### Requirement: Geräteanlage erzeugt den Sensor-Zugang automatisch

Beim Anlegen eines Geräts SHALL das System automatisch einen MQTT-Account der Rolle `sensor` mit dem abgeleiteten Username `{tenant_id}.{device_id}` anlegen, mit dem Gerät verknüpfen und die Zugangsdaten sowie die Gerätekonfiguration einmalig anzeigen. Weitere Accounts (`admin`, `nodered`) SHALL weiterhin manuell verwaltbar bleiben.

#### Scenario: Gerät anlegen

- **WHEN** ein Tenant-Admin ein Gerät `uwbox01` im Tenant `de-hh-privat-peddy` anlegt
- **THEN** existiert danach ein Sensor-Account `de-hh-privat-peddy.uwbox01`, ist mit dem Gerät verknüpft und seine ACL ist auf `umweltbox/de-hh-privat-peddy/uwbox01/#` begrenzt

#### Scenario: Zugangsdaten einmalig

- **WHEN** das Gerät angelegt wurde
- **THEN** werden Passwort und Tasmota-Config genau einmal angezeigt und nicht gespeichert

#### Scenario: Fehler beim Anlegen

- **WHEN** der MQTT-Zugang nicht provisioniert werden kann
- **THEN** wird auch das Gerät nicht angelegt und ein Fehler angezeigt

### Requirement: Die Rollen haben getrennte Rechte

`tenant-admin` SHALL den Tenant vollständig verwalten, Mitglieder einladen und Rollen ändern. `member` SHALL Geräte und MQTT-Accounts verwalten dürfen, soweit der Tenant es erlaubt. `viewer` SHALL nur lesen und einen Beitritt anfragen dürfen.

#### Scenario: Viewer legt Gerät an

- **WHEN** ein `viewer` versucht, ein Gerät oder einen MQTT-Account anzulegen
- **THEN** wird die Aktion verweigert

#### Scenario: Tenant-Admin entscheidet über Member-Rechte

- **WHEN** ein Tenant-Admin die Berechtigung für `member` zur Geräteverwaltung abschaltet
- **THEN** können `member` keine Geräte oder MQTT-Accounts mehr anlegen

### Requirement: Jeder User darf einen Tenant anlegen

Jeder angemeldete User SHALL einen Tenant beantragen dürfen und nach der Anlage `tenant-admin` dieses Tenants werden. Private Tenants SHALL direkt nutzbar sein; institutionelle Tenants SHALL den Status `pending` erhalten und vom Plattform-Admin freigegeben werden.

#### Scenario: Privater Tenant

- **WHEN** ein User einen privaten Tenant anlegt
- **THEN** ist er dessen `tenant-admin` und der Tenant ist sofort aktiv

#### Scenario: Institutioneller Tenant

- **WHEN** ein User einen institutionellen Tenant beantragt
- **THEN** ist der Tenant `pending`, der Anfrager `tenant-admin` und der Plattform-Admin wird per E-Mail benachrichtigt

#### Scenario: Rückfrage zum Antrag

- **WHEN** der Plattform-Admin zu einem Antrag eine Rückfrage stellt
- **THEN** wird sie per E-Mail an den Anfrager gesendet

### Requirement: Einladungen gehen nur an registrierte Konten

Ein Tenant-Admin SHALL einen bereits registrierten User per E-Mail einladen und dabei eine Rolle wählen. Eine Einladung an eine nicht registrierte E-Mail-Adresse SHALL abgelehnt werden.

#### Scenario: Einladung an unbekannte E-Mail

- **WHEN** ein Tenant-Admin eine E-Mail einlädt, zu der kein Konto existiert
- **THEN** wird die Einladung abgelehnt und der Tenant-Admin erhält einen Hinweis

### Requirement: Beitrittsanfragen haben einen vom Tenant-Admin verwalteten Status

Ein `viewer` SHALL Tenants auflisten und einen Beitritt anfragen dürfen. Eine Anfrage SHALL den Status `pending`, `approved` oder `rejected` besitzen, den der Tenant-Admin auch nachträglich ändern kann. Inhalte des Tenants SHALL erst ab `approved` sichtbar sein.

#### Scenario: Anfrage ist offen

- **WHEN** eine Anfrage den Status `pending` hat
- **THEN** sieht der anfragende User keine Inhalte des Tenants

#### Scenario: Anfrage wird freigegeben

- **WHEN** der Tenant-Admin die Anfrage auf `approved` setzt
- **THEN** sieht der anfragende User die für Viewer freigegebenen Inhalte

#### Scenario: Freigabe wird entzogen

- **WHEN** der Tenant-Admin eine bereits freigegebene Anfrage auf `rejected` setzt
- **THEN** endet der Lesezugriff des betroffenen Users

### Requirement: Es gibt genau einen Plattform-Admin

Das System SHALL genau einen Plattform-Admin besitzen, der über `.env` geseedet wird. Das Admin-Flag SHALL unabhängig von Tenant-Rollen gelten und SHALL nur für Freigaben, Anträge und Notfälle benötigt werden. Ein Notfallzugang über CLI und Datenbank SHALL dokumentiert sein.

#### Scenario: Kein zweiter Plattform-Admin

- **WHEN** ein User versucht sich selbst zum Plattform-Admin zu machen
- **THEN** bleibt das Admin-Flag unverändert

### Requirement: Die Verantwortung des Tenant-Admins ist dokumentiert

Die vollständige Verantwortung des Tenant-Admins für seinen Tenant SHALL im Repository und in der WebUI sichtbar dokumentiert sein.

#### Scenario: Hinweis in der WebUI

- **WHEN** ein Tenant-Admin die Tenant-Übersicht öffnet
- **THEN** wird ihm seine vollständige Verantwortung für Mitglieder, Geräte und Daten des Tenants angezeigt
