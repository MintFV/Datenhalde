# Tasks

## 1. Datenmodell und Datenbankmigration

- [ ] 1.1 `TenantMembership`-Modell mit `UNIQUE(user_id, tenant_id)` und Rollen `tenant-admin`/`member`/`viewer` ergänzen; Alembic-Migration erstellen und in den Unit-Tests die Constraints prüfen.
- [ ] 1.2 `users.tenant_id` als Übergangsspiegel weiterführen und bestehende Zuordnungen idempotent in Memberships überführen; Test mit einer Bestandsdatenbank-Kopie.
- [ ] 1.3 `users.is_platform_admin` ergänzen und beim Start aus `PLATFORM_ADMIN_EMAIL` idempotent setzen; Test: nur der konfigurierte Account erhält das Flag.
- [ ] 1.4 Normalisierte Spalten für User-Handle und MQTT-Username (Original + lowercase, Unique-Index) einführen; Kollisionen beim Testdatensatz erkennen und Unit-Test für CamelCase-Kollision schreiben.
- [ ] 1.5 `UNIQUE(tenant_id, device_id)` auf `devices` setzen; Test legt Duplikat im selben Tenant an und erwartet einen Fehler, gleiche ID in zwei Tenants bleibt erlaubt.
- [ ] 1.6 Consent-Felder (`opendata_consent_at`, `opendata_consent_version`) an `users` und `devices` ergänzen; Migration und Modelltest.
- [ ] 1.7 `tenants.members_can_manage_devices` mit Default `true` ergänzen; Test prüft Default und Umschalten.

## 2. Rollen, Einladungen und Berechtigungen

- [ ] 2.1 Zentrale Berechtigungsprüfung für Tenant-Rollen implementieren; Unit-Tests für jede Rolle und die Tenant-Einstellung.
- [ ] 2.2 Alle Tenant-, Geräte-, MQTT- und Admin-Routen auf Membership statt `users.tenant_id` umstellen; Playwright-Suite `selfservice` prüft Zugriff und Verweigerung.
- [ ] 2.3 Tenant-Admin-Einladung an registrierte Konten per E-Mail umsetzen (Rolle wählbar); Test: Einladung an unbekannte E-Mail wird abgelehnt.
- [ ] 2.4 Beitrittsanfragen mit Status `pending`/`approved`/`rejected` und nachträglicher Änderung durch den Tenant-Admin umsetzen; Tests für Sichtbarkeit der drei Zustände.
- [ ] 2.5 Admin-Oberfläche für Tenant-Freigabe, Rückfragen per E-Mail und Suspendierung erweitern; Template- und Unit-Test für die E-Mail-Auslösung.

## 3. Tenant-ID und Antragsprozess

- [ ] 3.1 `generate_tenant_id` um die Stadt bei Kollision erweitern (`de-{bl}-{stadt}-{typ}-{name}`); Unit-Tests für Primärschema, Kollision und unveränderte bestehende ID.
- [ ] 3.2 Privaten Tenant-Flow mit Erklärtext, Wahl zwischen Handle und E-Mail-Kodierung, Vorschau und Bestätigung umsetzen; Test prüft Vorschau und Abbruch ohne Anlage.
- [ ] 3.3 Validierung und Normalisierung der Tenant-ID (`^[a-z]{2}-[a-z]{2}-[a-z0-9-]+$`) zentralisieren; Test mit Großbuchstaben, Umlauten und Sonderzeichen.
- [ ] 3.4 Institutionellen Antrag mit Status `pending` und Benachrichtigung des Plattform-Admins umsetzen; Test: Antrag erzeugt `pending` und eine E-Mail.
- [ ] 3.5 Änderung der Tenant-ID über die WebUI verhindern und auf die Migrationsprozedur verweisen; Test erwartet Ablehnung.

## 4. MQTT-Identitäten und ACL

- [ ] 4.1 `mqtt_username()` als einzige Username-Quelle einführen (`{tenant}.{device}` bzw. `{tenant}.{role}`) und freie Eingaben entfernen; Unit-Tests für Geräte- und Rollen-Accounts.
- [ ] 4.2 Case-insensitive Eindeutigkeit gegen DB und `mosquitto.passwd` prüfen; Test: `Peddy` wird bei vorhandenem `peddy` abgelehnt, CamelCase bleibt sichtbar.
- [ ] 4.3 ACL-Ableitung härten: kein Username-Fallback, Sensor ohne Gerät wird abgelehnt; Unit-Tests für alle Rollen.
- [ ] 4.4 Tasmota-Backlog und QR auf die neue Identität und das neue Topic-Schema umstellen; bestehender Test in `device-config-download` bleibt grün.
- [ ] 4.5 ACL-Smoketest auf das neue Namensschema erweitern und auf dem Testsystem `SMOKE_OK` nachweisen.

## 5. Open Data und Wegwerf-Domains

- [ ] 5.1 Open-Data-Erklärung mit Version bei der Registrierung einbauen und Consent speichern; Test ohne Bestätigung verhindert Registrierung.
- [ ] 5.2 Open-Data-Bestätigung bei der Geräteanlage einbauen und am Gerät speichern; Test ohne Bestätigung verhindert Anlage.
- [ ] 5.3 `disposable_email_domains.yaml` mit Metadaten anlegen und beim Registrierungsformular exakt sowie für Subdomains prüfen; Tests für gelistete Domain, Subdomain und normale Adresse.
- [ ] 5.4 Dokumentieren, wie die Liste aktualisiert wird; Test lädt einen Eintrag und prüft die Metadatenfelder.

## 6. Grafana

- [ ] 6.1 Ordner pro Tenant und Admin-Ordner provisionieren und Folder-Permissions auf die Tenant-Mitglieder begrenzen; API-Test für erlaubten und verweigerten Zugriff.
- [ ] 6.2 Tenant-Dashboard-Vorlage mit konstanter, nicht editierbarer Tenant-Variable und fester InfluxDB-Quelle erstellen; Test prüft, dass die Variable im UI nicht änderbar ist.
- [ ] 6.3 Admin-Vergleichs-Dashboard für mehrere Tenants im Admin-Ordner anlegen; Test prüft mehrfache Tenant-Auswahl und Verweigerung für Tenant-User.
- [ ] 6.4 Öffentliches Dashboard über öffentlichen Link ohne Login bereitstellen; Test prüft Erreichbarkeit ohne Anmeldung und Verweigerung anderer Bereiche.
- [ ] 6.5 Login-Modell umsetzen: Pro-Nutzer-Login prüfen, sonst geteilten Login pro Tenant; Test beschreibt den gewählten Fallback.
- [ ] 6.6 Sicherstellen, dass Dashboards ausschließlich lesende Queries verwenden; Query-Inspector-Test oder statische Prüfung der JSON-Dateien.

## 7. Migration und Betrieb

- [ ] 7.1 Migrationsanleitung für Tenant-Admins (Tasmota umkonfigurieren, Abnahme, Rollback) in `docs/` schreiben; Ablauf einmal gegen uwbox01 durchspielen.
- [ ] 7.2 Betriebsanleitung inklusive Zeitfenster, Rollback und Abnahmekriterien schreiben; Review durch den Betreiber.
- [ ] 7.3 InfluxDB-Backfill für ein Gerät umsetzen (Zeitfenster lesen, mit neuen Tags schreiben, Anzahl/Zeitraum vergleichen); Testlauf ohne Löschung der Originaldaten.
- [ ] 7.4 Neue Struktur mit uwbox22 aufbauen und Datenfluss verifizieren, ohne das Gerät umzukonfigurieren.
- [ ] 7.5 uwbox01 in den privaten Tenant migrieren: Backfill, Geräteumkonfiguration, Abnahme (neues Topic, Influx-Punkte, Dashboard, ACL-Smoke).
- [ ] 7.6 uwbox23 migrieren, dokumentierte Reihenfolge einhalten und Abnahme durchführen.
- [ ] 7.7 uwbox02 migrieren und Abnahme durchführen.
- [ ] 7.8 Rollback für ein Gerät einmal real durchspielen und dokumentieren.
- [ ] 7.9 Einmonatige Beobachtung einplanen und nach Ablauf die Altstruktur nach Bestätigung zurückbauen und Altdaten archivieren.

## 8. Dokumentation

- [ ] 8.1 `docs/Projekt-Meta-Doku/03` (MQTT), `04` (InfluxDB) und `05` (Onboarding) auf den neuen Stand bringen; Doku-Review gegen die implementierten Routen.
- [ ] 8.2 `docs/TASMOTA_SETUP.md` um Migrations- und Umkonfigurationsschritte ergänzen; Anleitung auf einem Testgerät verifizieren.
- [ ] 8.3 Verantwortung des Tenant-Admins im Repo und in der WebUI dokumentieren; Screenshot-/Template-Test.
- [ ] 8.4 Notfallzugang über CLI/Datenbank dokumentieren (Admin-Flag setzen, Passwort zurücksetzen); Kommandos auf dem Testsystem einmal ausführen.

## 9. Integration und Abnahme

- [ ] 9.1 `ruff`, `mypy` und alle Selfservice-Unit-Tests ausführen; CI-äquivalenten Lauf grün nachweisen.
- [ ] 9.2 Playwright-Suiten `selfservice`, `grafana` und `nginx` gegen den lokalen Stack ausführen; Ergebnisse dokumentieren.
- [ ] 9.3 End-to-End-Abnahme mit einem frischen privaten und einem institutionellen Tenant durchführen; Nachweise für Registrierung, Freigabe, Einladung, Dashboard und Datenfluss festhalten.
- [ ] 9.4 `./tests/mqtt-acl-smoke.sh` nach allen Änderungen ausführen und `SMOKE_OK` nachweisen.
- [ ] 9.5 Abgleich InfluxDB-Tenants gegen Selfservice-Tenants als Prüfskript umsetzen und einmal laufen lassen.

## Workflow follow-up

- Change nach erfüllter Review-Anforderung archivieren (`openspec archive`).
- Ergebnis nach dem Archiv prüfen (`openspec validate --specs`).
