# Spec Delta

## ADDED Requirements

### Requirement: MQTT-Usernamen folgen einer erzwungenen Konvention

Ein MQTT-Username SHALL automatisch aus Tenant und Verwendungszweck gebildet werden: `{tenant_id}.{device_id}` für Geräte-Accounts und `{tenant_id}.{role}` für Rollen-Accounts. Eine frei wählbare Abweichung SHALL nicht möglich sein.

#### Scenario: Sensor-Account für ein Gerät

- **WHEN** für Tenant `de-hh-mintfv` und Gerät `uwbox23` ein Sensor-Account angelegt wird
- **THEN** lautet der MQTT-Username `de-hh-mintfv.uwbox23`

#### Scenario: Admin-Account eines Tenants

- **WHEN** für Tenant `de-hh-mintfv` ein Admin-Account angelegt wird
- **THEN** lautet der MQTT-Username `de-hh-mintfv.admin`

### Requirement: MQTT-Usernamen sind case-insensitive eindeutig

Zwei MQTT-Usernamen SHALL sich nicht nur in Groß-/Kleinschreibung unterscheiden. CamelCase SHALL erlaubt sein und die gewählte Schreibweise SHALL erhalten bleiben.

#### Scenario: Kollision durch Schreibweise

- **WHEN** `Peddy` angelegt werden soll, obwohl `peddy` existiert
- **THEN** wird der neue Account abgelehnt

### Requirement: Geräte-IDs sind pro Tenant eindeutig

Innerhalb eines Tenants SHALL jede `device_id` nur einmal existieren. Über Tenants hinweg darf dieselbe `device_id` vorkommen.

#### Scenario: Doppelte Geräte-ID im Tenant

- **WHEN** im selben Tenant ein zweites Gerät mit derselben `device_id` angelegt wird
- **THEN** wird das Anlegen abgelehnt

#### Scenario: Gleiche Geräte-ID in zwei Tenants

- **WHEN** zwei Tenants jeweils ein Gerät `esp01` anlegen
- **THEN** sind beide erlaubt, weil ihre Topics durch die Tenant-ID getrennt sind

### Requirement: ACL-Regeln werden aus der erzwungenen Identität abgeleitet

Die ACL eines Geräte-Accounts SHALL ausschließlich aus dessen Tenant, dessen Gerät und dessen Rolle abgeleitet werden. Der Username SHALL nicht als Ersatz für eine fehlende Gerätezuordnung dienen.

#### Scenario: Sensor ohne Gerät

- **WHEN** ein Sensor-Account ohne verknüpftes Gerät angelegt werden soll
- **THEN** wird er abgelehnt und es entsteht keine ACL-Regel

#### Scenario: Geräte-Account

- **WHEN** ein Sensor-Account für ein Gerät angelegt wird
- **THEN** erhält er nur `write umweltbox/{tenant}/{device}/#`, `read .../cmnd/#` und `read $SYS/broker/version`
