# Proposal

## Why

Die Plattform hat heute drei getrennte Identitätswelten (Selfservice-Login, MQTT-Accounts, Grafana-Logins), und der Tenant ist noch nicht durchgängig der Anker für Namen, Rechte und Daten. Dadurch sind Berechtigungen schwer nachvollziehbar, Tenant-IDs nicht überall eindeutig beschreibend und eine Umstellung einzelner Geräte ohne Parallelbetrieb riskant. Der Bestand ist noch klein genug, um das Modell behutsam zu konsolidieren.

## What Changes

- **Membership-Modell**: Ein User ist eine globale Identität (E-Mail als Login-Identifier, frei wählbarer Anzeigename). Er gehört über Mitgliedschaften n:m zu Tenants, jeweils mit Rolle `tenant-admin`, `member` oder `viewer`.
- **Tenant-Anlage**: Private Tenants legt der User selbst an. Institutionelle Tenants beantragt jeder User; die Freigabe erfolgt durch den Plattform-Admin über die Admin-Oberfläche, Rückfragen per E-Mail an den Anfrager.
- **Einladungen und Beitritte**: Eingeladen werden können nur bereits registrierte Konten. `viewer` darf Tenants auflisten und einen Beitritt anfragen; der Tenant-Admin verwaltet die Zustände `pending`, `approved`, `rejected` und kann sie nachträglich ändern. Erst `approved` gewährt Sichtbarkeit.
- **Tenant-ID**: Beschreibendes, eineindeutiges Schema. Institutionell `de-{bundesland}-{typ}-{name}`, bei Kollision mit Stadt `de-{bundesland}-{stadt}-{typ}-{name}`; privat `de-{bundesland}-privat-{slug}` oder mit bewusst gewählter E-Mail-Kodierung. Die ID ist in Phase 1 unveränderlich.
- **MQTT-Identitäten**: Der Username wird erzwungen (`{tenant_id}.{device_id}` für Geräte, `{tenant_id}.{role}` für Rollen-Accounts). CamelCase ist erlaubt; Eindeutigkeit gilt case-insensitive. `(tenant_id, device_id)` wird eindeutig.
- **Grafana**: Jeder Tenant kann eigene Dashboards in seinem Bereich erstellen; die Quelle ist fest verdrahtet und nur lesend auf InfluxDB. Zusätzlich gibt es systemweite bzw. Admin-Dashboards sowie kuratierte öffentliche Dashboards. Ein Login pro Nutzer mit Zugriff auf berechtigte Tenants wird angestrebt, ein geteilter Login pro Tenant ist der Fallback für Phase 1.
- **Open Data**: Bei User-Anlage und bei Geräteregistrierung wird die Einwilligung zur grundsätzlichen Veröffentlichung und späteren Bereitstellung der Daten abgefragt und bestätigt. Ein technischer `public`-Schalter pro Gerät ist dafür nicht vorgesehen; öffentlich sichtbar wird über kuratierte Dashboards. Download von Zeitreihen (ggf. als MCP-Schnittstelle) ist ein späteres Thema.
- **Migration**: Neue Strukturen laufen parallel zur alten. Geräte werden einzeln migriert und Daten dupliziert. uwbox01, uwbox22 und uwbox23 sind migriert und abgenommen; uwbox22 wurde nach dem parallelen Aufbau zusätzlich dauerhaft am Gerät umkonfiguriert. uwbox02 wird wegen fehlenden Gerätezugriffs nicht migriert. uwboxsebo wurde zusätzlich im Workshop mit neuer Identität und InfluxDB-Datenfluss getestet; die vollständige Migration einschließlich Backfill und dauerhaftem Betrieb steht dort noch aus. Nach einem Monat unauffälligen Dauerbetriebs wird die Altstruktur zurückgebaut und archiviert. Ein Rollback pro Gerät bleibt möglich; ein einmaliger realer Rollback-Test ist nicht Bestandteil der Abnahme.
- **BREAKING**: Tenant-IDs, MQTT-Usernamen und daraus abgeleitete Topics/Tags ändern sich; bestehende Geräte müssen umkonfiguriert werden.
- **Selfservice-Verantwortung**: Die vollständige Verantwortung des Tenant-Admins für seinen Bereich wird im Repo und in der WebUI dokumentiert. Der Plattform-Admin existiert als einziger Account (Seed über `.env`) und dient nur Notfällen; ein CLI/DB-Notfallweg wird dokumentiert.

## Capabilities

### New Capabilities

- `tenant-identity`: Globale User-Identität, Tenant-Mitgliedschaften und Rollen, Einladungen, Beitrittsanfragen, Plattform-Admin und die Verantwortlichkeit des Tenant-Admins.
- `tenant-naming`: Schema und Eindeutigkeit der Tenant-ID für institutionelle und private Tenants, Unveränderlichkeit und Migrationsfreiheit der Namen.
- `tenant-migration`: Parallelbetrieb, geräteweise Migration inklusive Umkonfiguration, Daten-Duplizierung, Rollback-Fenster, Abnahmekriterien und Rückbau der Altstruktur.
- `open-data-publication`: Einwilligung zur Datenveröffentlichung bei User- und Geräteregistrierung, kuratierte öffentliche Dashboards sowie der spätere Datenexport.

### Modified Capabilities

- `mqtt-access-control`: Erzwungene MQTT-Username-Konvention, case-insensitive Eindeutigkeit, eindeutige Geräte-IDs pro Tenant und daraus abgeleitete ACL-Regeln.
- `grafana-dashboards`: Tenant-eigene Dashboards mit Bereichstrennung, systemweite/Admin-Dashboards und öffentliche Dashboards mit rein lesendem InfluxDB-Zugriff.
- `device-config-download`: Tasmota-Backlog verwendet `Topic {device_id}` und `FullTopic umweltbox/{tenant_id}/%topic%/%prefix%/`, damit Tenant und Gerät im Pfad bleiben und keine doppelte Wurzel entsteht.
- `selfservice-account-security`: Case-insensitive Username-Prüfung, Sperrliste für Wegwerf-E-Mail-Domains mit Metadaten und sichere Seeding des Plattform-Admins.

## Impact

- **Selfservice** (`selfservice/app`): Datenmodell (Membership statt `users.tenant_id`), Registrierung/Einwilligung, Tenant-Antrag und -Freigabe, Einladungen, Beitrittsanfragen, MQTT- und Geräteverwaltung, Admin-Oberfläche, E-Mail-Versand.
- **Broker** (`mosquitto/`): ACL- und Passwd-Erzeugung, Namenskonvention, Migration bestehender Identitäten.
- **InfluxDB**: Tag-Konsistenz `tenant_id`, Kopie historischer Punkte bei Tenant-Wechsel von Geräten.
- **Grafana**: Provisioning, Folder-Permissions, öffentliche Dashboards, Login-Modell.
- **Dokumentation**: `docs/Projekt-Meta-Doku/03`, `04`, `05`, `docs/TASMOTA_SETUP.md`, Betriebs-/Notfalldoku.
- **Tests**: Unit-Tests im Selfservice, Playwright-Suites, MQTT-ACL-Smoketest, Migrations-Abnahme.
