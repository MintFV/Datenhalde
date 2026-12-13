# Spec Delta

## Purpose

Beschreibt das Namensschema der Tenant-ID, ihre Eindeutigkeit und Unveränderlichkeit sowie die Wahlmöglichkeit privater Tenants zwischen Handle und E-Mail-Kodierung.

## ADDED Requirements

### Requirement: Die Tenant-ID ist selbstbeschreibend

Eine Tenant-ID SHALL mit `de-{bundesland}` beginnen, damit Ort der Datenerhebung erkennbar bleibt. Institutionelle Tenants SHALL dem Schema `de-{bundesland}-{typ}-{name}` folgen; private Tenants SHALL `de-{bundesland}-privat-{slug}` verwenden.

#### Scenario: Institutioneller Tenant

- **WHEN** ein Gymnasium in Hamburg-Altona einen Tenant beantragt
- **THEN** beginnt die erzeugte ID mit `de-hh-` und enthält Typ und Namen

#### Scenario: Privater Tenant

- **WHEN** ein User in Hamburg einen privaten Tenant anlegt
- **THEN** hat die ID die Form `de-hh-privat-{slug}`

### Requirement: Die Tenant-ID ist eineindeutig

Eine Tenant-ID SHALL global eindeutig sein. Ist die Wunsch-ID bereits vergeben, SHALL für institutionelle Tenants die Stadt in die ID aufgenommen werden. Die zuerst vergebene ID SHALL unverändert bleiben.

#### Scenario: Gleicher Schulname

- **WHEN** ein zweites Gymnasium desselben Namens im selben Bundesland einen Tenant beantragt
- **THEN** enthält seine ID zusätzlich die Stadt und die bestehende ID bleibt unverändert

#### Scenario: Doppelter Handle

- **WHEN** ein privater Tenant mit einem bereits vergebenen Handle angelegt wird
- **THEN** wird er abgelehnt, bis der User einen anderen Handle oder die E-Mail-Kodierung wählt

### Requirement: Die ID wird aus Zeichen eines sicheren Alphabets gebildet

Eine Tenant-ID SHALL ausschließlich aus Kleinbuchstaben, Ziffern und Bindestrichen bestehen und SHALL mit dem Muster `^[a-z]{2}-[a-z]{2}-[a-z0-9-]+$` übereinstimmen.

#### Scenario: Ungültige Zeichen

- **WHEN** ein Name Großbuchstaben, Umlaute, Leerzeichen oder Sonderzeichen enthält
- **THEN** werden sie in eine gültige Kleinbuchstaben-Slug-Form überführt

### Requirement: Private Tenants wählen zwischen Handle und E-Mail-Kodierung

Vor der Erzeugung einer privaten Tenant-ID SHALL der User mit einem Erklärtext zwischen der Verwendung seines Handles und der Kodierung seiner E-Mail-Adresse wählen. Beide Varianten SHALL mit Vorschau dargestellt werden. Die E-Mail-Variante SHALL vor der Wahl ausdrücklich als dauerhaft öffentlich sichtbar gekennzeichnet werden.

#### Scenario: Wahl der E-Mail-Variante

- **WHEN** der User die E-Mail-Kodierung wählt
- **THEN** zeigt die Vorschau die resultierende Tenant-ID und weist auf die dauerhafte Öffentlichkeit hin

#### Scenario: Abbruch nach Vorschau

- **WHEN** der User die Erzeugung vor der Bestätigung abbricht
- **THEN** wird kein Tenant angelegt

### Requirement: Die Tenant-ID ist in Phase 1 unveränderlich

Eine vergebene Tenant-ID SHALL nicht über die WebUI geändert werden können. Eine Umbenennung SHALL nur über eine dokumentierte Migrationsprozedur möglich sein, die MQTT-Topics, InfluxDB-Tags und Grafana-Bezüge gemeinsam umstellt.

#### Scenario: Umbenennung in der WebUI

- **WHEN** ein Tenant-Admin versucht, die Tenant-ID zu ändern
- **THEN** wird die Änderung abgelehnt und auf die Migrationsprozedur verwiesen
