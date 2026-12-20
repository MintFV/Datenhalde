# Design

## Context

Siehe `proposal.md` für Motivation und Scope. Maßgebliche Ausgangslage:

- **Selfservice** (Flask, SQLite): `User`, `Tenant`, `MqttAccount`, `Device`; ein User hängt heute über `users.tenant_id` an höchstens einem Tenant. MQTT-Accounts werden in `mosquitto.passwd`/`mosquitto.acl` geschrieben und per Reload-Sidecar geladen.
- **MQTT**: Usernames sind frei wählbar; die ACL wird aus Rolle, Tenant und optional Gerät gebildet. Die passwd-Datei trennt Name und Hash mit `:`.
- **InfluxDB 3 Core**: eine Datenbank `mintfv`, Measurement `sensors`, Tags `tenant_id`, `device_id`, `category`, `sensor_type`; Tags sind unveränderlich. Tokens sind nur als Admin-Tokens verfügbar.
- **Grafana**: ein provisioniertes Dashboard, Tenant-Auswahl aus den Daten, eigener Login-Bestand, keine Bereichstrennung.
- **Bestand**: wenige Geräte, ein Verein-Tenant; die Migration muss behutsam und rückholbar sein.

## Goals / Non-Goals

**Goals:**
- Mitgliedschaftsmodell mit Rollen als stabile Grundlage für alle weiteren Tenant-Funktionen.
- Erzwungene, eindeutige Namen in MQTT und Datenbank, damit ACL, Topics und Influx-Tags konsistent bleiben.
- Grafana-Bereiche pro Tenant mit lesendem Datenzugriff.
- Geräteweise Migration mit Duplizierung, Abnahme und Rollback über einen Monat.
- Open-Data-Einwilligung als nachweisbare Zustimmung statt technischem Sichtbarkeitsschalter.

**Non-Goals:**
- Ein externer OIDC-Provider (Keycloak/Authentik) in dieser Phase; die User-Tabelle bleibt Identitätsquelle, ein späterer Wechsel bleibt möglich.
- Per-Tenant-InfluxDB-Tokens oder -Datenbanken (in 3 Core nicht möglich).
- Benutzerdefinierte Node-RED-Flows.
- Datenexport und MCP-Schnittstelle (im Design als Zielbild vermerkt, nicht umgesetzt).

## Decisions

### 1. Membership-Tabelle statt `users.tenant_id`

Neue Tabelle `tenant_memberships(id, user_id, tenant_id, role, created_at)` mit `UNIQUE(user_id, tenant_id)` und Fremdschlüsseln. Rollen sind `tenant-admin`, `member`, `viewer`.

- **Warum:** Variante C aus der Diskussion; ein User kann gleichzeitig privat, schulisch und im Verein aktiv sein.
- **Alternativen:** `users.tenant_id` beibehalten (verwirft Mehrfachzugehörigkeit) oder eine zweite `user_tenants`-Tabelle nur lesend einführen (doppelte Wahrheit).
- **Migration:** `users.tenant_id` bleibt vorerst bestehen und wird in Phase 1 aus der Membership gespiegelt, bis alle Lesestellen umgestellt sind.

### 2. Rollen und Tenant-Einstellung

Eine zentrale Berechtigungsprüfung bildet die Rollen ab: `tenant-admin` verwaltet Mitglieder und Tenant; `member` darf Geräte und MQTT-Accounts, solange `tenants.members_can_manage_devices` aktiv ist; `viewer` liest und fragt einen Beitritt an. Der Schalter ist pro Tenant durch den Tenant-Admin steuerbar.

- **Warum:** Der User wollte es „per Schalter“ entscheidbar; eine feste Matrix wäre zu unflexibel.
- **Alternativ:** hart codierte Rechte (einfacher, aber nicht konfigurierbar).

### 3. Case-insensitive Eindeutigkeit über normalisierte Spalten

Für User-Handles und MQTT-Usernames werden Originalwert und ein normalisierter Wert (lowercase) gespeichert; der Unique-Index liegt auf dem normalisierten Wert. Die Anzeige und die Broker-Konfiguration nutzen den Originalwert.

- **Warum:** SQLite-Collations (`NOCASE`) sind nicht portabel und greifen nur bei einfachen Vergleichen; normalisierte Spalten funktionieren unabhängig von der Datenbank und erlauben CamelCase-Anzeige.
- **Alternativ:** `COLLATE NOCASE` am Spalten-Definition (SQLite-spezifisch), oder Usernames immer klein speichern (widerspricht CamelCase-Wunsch).
- **Migration:** Bestehende Einträge werden geprüft; bei Kollision muss der Betreiber entscheiden, welcher Account bestehen bleibt.

### 4. Tenant-ID-Erzeugung mit optionaler Stadt

`generate_tenant_id(name, bundesland, school_type, city, existing)`:

1. Basis: `de-{bundesland}-{typ}-{slug(name)}`.
2. Bei Kollision: `de-{bundesland}-{slug(stadt)}-{typ}-{slug(name)}`.
3. Für private Tenants: `de-{bundesland}-privat-{slug(handle)}` oder, auf ausdrücklichen Wunsch, kodierte E-Mail.

Die Regex `^[a-z]{2}-[a-z]{2}-[a-z0-9-]+$` bleibt gültig. IDs sind in der WebUI unveränderlich; Änderungen nur über eine dokumentierte Migrationsprozedur.

- **Warum:** „Der erste hat Glück“; bestehende IDs bleiben stabil, die Stadt erscheint nur bei Bedarf.
- **Alternativ:** Stadt immer kodieren (bricht bestehende IDs) oder Suffix `-2` (nicht selbsterklärend).

### 5. Erzwungene MQTT-Identitäten

`mqtt_username(tenant_id, role, device_id)` ist die einzige Stelle, die Usernames bildet: `{tenant_id}.{device_id}` bzw. `{tenant_id}.{role}`. Der Punkt ist als Trenner sicher, weil Tenant-IDs und Geräte-IDs keine Punkte enthalten. `provision_mqtt_account` akzeptiert keinen freien Username mehr.

- **Warum:** ACL, Topic und Influx-Tag lassen sich dann eindeutig aus Tenant und Gerät ableiten.
- **Alternativ:** Bindestrich als Trenner (mehrdeutig, weil Tenant-IDs Bindestriche enthalten) oder Doppelpunkt (kollidiert mit dem passwd-Format).
- **Migration bestehender Identitäten:** Alte Namen (z. B. `de-hh-mintfv-uwbox23`) werden auf `{tenant}.{device}` abgebildet und erst nach erfolgreicher Geräteumstellung entfernt.

### 6. Geräte-Eindeutigkeit in der Datenbank

`Device` erhält `UNIQUE(tenant_id, device_id)`. Bestehende Duplikate werden vor der Migration bereinigt (aktuell keine produktiven Geräte).

### 7. Grafana: Ordner pro Tenant, ein Org

Ein Grafana-Org, pro Tenant ein Ordner mit Folder-Permissions für die Tenant-Mitglieder, dazu ein Admin-Ordner nur für den Plattform-Admin. Die InfluxDB-Datasource ist fest in den Dashboards verdrahtet; der Tenant-Filter ist eine konstante, nicht editierbare Variable. Öffentliche Dashboards werden zentral erstellt und über Grafanas Public-Dashboard-Link ohne Login veröffentlicht.

- **Warum:** Ordner-Permissions sind in Grafana OSS verfügbar und trennen sauber ohne mehrere Orgs; per-Tenant-Orgs wären mehr Verwaltungsaufwand.
- **Fallback:** geteilter Login pro Tenant, falls Pro-Nutzer-Konten in Phase 1 nicht praktikabel sind.
- **Risiko Token:** Der Grafana-Token hat in 3 Core faktisch Admin-Rechte; „nur lesen“ wird durch Dashboard-Inhalte und Prozessregeln sichergestellt, nicht durch das Token. Rotation bleibt vorgesehen.
- **Alternativ:** Grafana-Orgs pro Tenant (stärkere Trennung, aber aufwändiger).

### 8. InfluxDB-Migration durch Kopie, nicht Update

Tags sind unveränderlich; bei einem Tenant-Wechsel werden Punkte mit neuen Tags neu geschrieben. Ablauf pro Gerät: begrenztes Zeitfenster festlegen → Punkte lesen (SQL) → mit neuen Tags schreiben → Anzahl und Zeitraum vergleichen → erst danach altes Gerät umstellen. Während des Cutovers schreibt Node-RED die neuen Punkte zusätzlich über den neuen Topic-Pfad. Die genaue Kopiermechanik (CLI-Write vs. Node-RED-Backfill) wird in den Tasks verifiziert.

- **Alternativ:** MQTT-Bridge mit Topic-Umschreibung (dupliziert nur neue Nachrichten, nicht die Historie).

### 9. Open-Data-Einwilligung als Datenfeld

`users` und `devices` erhalten `opendata_consent_at` und `opendata_consent_version`. Der Einwilligungstext liegt versioniert im Repo. Es gibt kein `public`-Flag; öffentliche Sichtbarkeit entsteht ausschließlich über kuratierte Dashboards.

### 10. Wegwerf-Domain-Liste als YAML

`selfservice/app/auth/disposable_email_domains.yaml` mit Einträgen `{domain, first_seen, updated, source}`. Laden beim Start, Abgleich exakt und für Subdomains. Pfad per Konfiguration überschreibbar.

### 11. Plattform-Admin per `.env`

`is_platform_admin` ist ein eigenes Boolean am User, unabhängig von Tenant-Rollen. Beim Start wird `PLATFORM_ADMIN_EMAIL` idempotent gesetzt (nur setzen, nie andere Admins anlegen). Der Notfallweg (CLI/DB) wird dokumentiert.

- **Warum:** Kein zweiter Admin, aber auch kein Aussperren, wenn der Account nicht erreichbar ist.

### 12. Migrationsphasen

| Phase | Inhalt und Ist-Stand | Rollback |
|---|---|---|
| 0 | Neue Tabellen/Spalten und Grafana-Bereiche parallel anlegen, alte Pfade unverändert; abgeschlossen | Alte Tabellen bleiben führend |
| 1 | uwbox22 für Aufbau und Test der neuen Struktur; abgeschlossen und zusätzlich dauerhaft am Gerät umkonfiguriert | Gerät auf alte Config, alte Daten bleiben |
| 2 | uwbox01 in peddys privaten Tenant, inkl. Historienkopie und Geräteumkonfiguration; vor Phase 1 vorgezogen und inzwischen abgenommen | Gerät auf alte Config, alte Daten bleiben |
| 2a | uwboxsebo im Workshop mit neuer Identität und InfluxDB-Datenfluss getestet; keine vollständige Migration oder Dauerbeobachtung. Backfill, erneute Abnahme und dauerhafte Installation bleiben offen | alter Datenbestand bleibt erhalten; Workshop nicht als produktiver Cutover werten |
| 3 | uwbox23 nach Abschluss von Phase 1 abgenommen; uwbox02 entfällt wegen fehlenden Gerätezugriffs | pro Gerät |
| 4 | Ein Monat Parallelbetrieb und Abnahmeüberwachung pro Gerät ab bestandener Abnahme und tatsächlichem Dauerbetrieb; Workshop-Zeit zählt nicht | pro Gerät |
| 5 | Altstruktur zurückbauen, Altdaten archivieren, nach dem spätesten Monatsabschluss aller Geräte | nur mit Bestätigung |

Die Abweichung von der ursprünglich geplanten Reihenfolge wird nachträglich dokumentiert. Sie verkürzt weder die Abnahme- noch die Beobachtungsanforderungen. Der einmalige reale Rollback-Test entfällt; die Rollback-Fähigkeit und die dokumentierten Schritte bleiben erhalten und sind nicht Bestandteil der Abnahme.

## Risks / Trade-offs

- **Datenverlust bei Tag-Umschreibung** → Kopie vor Löschung, Zeitfenster begrenzen, Anzahl/Zeitraum vergleichen, Originaldaten erst nach einem Monat archivieren.
- **Gerät bleibt während der Umkonfiguration stumm** → Wartungsfenster, Anleitung mit Rollback-Schritten, ein Gerät pro Schritt.
- **Grafana-Folder-Permissions decken nicht alle Fälle in OSS ab** → früh prototypisch prüfen; Fallback geteilter Login pro Tenant.
- **Admin-Token von Grafana kann mehr als lesen** → Dashboards nur mit `SELECT`, Token-Rotation, kein Schreibpfad aus Grafana.
- **Case-insensitive Umstellung bringt bestehende Kollisionen ans Licht** → vor Migration prüfen und manuell auflösen.
- **Ein Monat doppelte Daten** → Speicherbedarf prüfen; Altdaten danach archivieren statt löschen.
- **Single Plattform-Admin** → dokumentierter CLI/DB-Notfallweg.

## Open Questions

- Exakter Speicherort und Format des Altdaten-Archivs (nach dem Rückbau).
- Default-Wert von `members_can_manage_devices` für neue Tenants.
- Ob der Pro-Nutzer-Grafana-Login in Phase 1 umsetzbar ist oder zunächst der geteilte Login pro Tenant greift.
- Konkrete Filter der öffentlichen Dashboards (Tenant, Gerät, Sensor, Zeitraum).
- Details der späteren Export-/MCP-Schnittstelle.
