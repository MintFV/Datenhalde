# Doku–Code-Abgleich & Selfservice-Fachlichkeiten (Stand 2026-11-19)

## 0. Methode und Scope

Verglichen wurden:

- **Code:** kompletter `selfservice/`-App (Routes, Forms, Models, Service, Templates, Migration, Tests), `docker-compose.yaml`, nginx-/mosquitto-Configs, Helper-Skripte, CI-Workflows.
- **Doku:** `README.md`, `AGENTS.md`, `BACKUP.md`, `selfservice/README.md`, `docs/Projekt-Meta-Doku/01–09`, `docs/TASMOTA_SETUP.md`, Service-READMEs, `.github/*.md`, `env.example`, `blue-team-audit/` (lokal, gitignoriert).
- **Produktive Laufzeit:** `mintfv.peddy.net` (read-only via `mintfv.peddy.net`-Zugang), `docker ps`, Git-Status, SQLite-DB, mosquitto.acl, nginx-Config, laufender Container.

**Quelle der Wahrheit ist der Code bzw. die produktive Laufzeit, nicht die Doku.** Die Meta-Doku (01–09) ist überwiegend ein *Zielbild* aus Januar 2026 und wurde seither nur punktuell (InfluxDB-3-Hinweise) nachgezogen.

---

## 1. Gesamturteil

| Bereich | Bewertung |
|---|---|
| Infrastruktur-Doku (README, compose, UIDs, Ports, Security) | **weitgehend konsistent** |
| Selfservice-README | **teilweise veraltet** (Rate-Limits, Image, Routen, Defaults, Frontend) |
| MQTT-ACL-/Topic-Doku (03) vs. Implementierung | **deutliche Drift** (Rollen, Topic-Namen, $SYS) |
| Onboarding-/Architektur-Doku (02, 05, 09) vs. Code | **Zielbild, nicht Realität** – große Lücke |
| Produktive Laufzeit vs. Git | CSS-Stand war uncommitted und live → **inzwischen nachgezogen** (Commit `16a4b9b`); Produktion liegt damit einen Commit zurück |

**Kurzfassung:** Die Plattform-Infrastruktur ist gut dokumentiert und deckt sich mit dem Compose-Stack. Der Selfservice ist funktional deutlich kleiner als in der Meta-Doku beschrieben: Es gibt Registrierung/Login/Passwort-Reset und eine MQTT-Account-CRUD – aber **keinen** Tenant-/Device-/Onboarding-/Config-Download-/Monitoring-/Admin-Flow. In Produktion wird die MQTT-Verwaltung überhaupt nicht genutzt (0 Tenants, 0 Accounts, 0 Devices); ACLs werden manuell gepflegt.

---

## 2. Detaillierte Abweichungen

### 2.1 Selfservice-README (`selfservice/README.md`)

| ID | Schwere | Doku-Aussage | Code / Realität | Beleg |
|---|---|---|---|---|
| D1 | hoch | Rate-Limits: Registrierung 3/h, Login 5/min, Reset 3/h, Resend 3/h, Passwort 5/h (Z. 120–126) | `109/hour` bzw. `109/minute`; global zusätzlich `60/minute` | `app/auth/routes.py:85,130,202,264,293`; `app/extensions.py:35` |
| D2 | mittel | MQTT-Passwort-Änderung: `/selfservice/mqtt/<id>/passwort-aendern` (Z. 117) | Route ist `/selfservice/mqtt/<int:account_id>/passwort` | `app/mqtt/routes.py:153` |
| D3 | mittel | Image `python:3.12-slim` (Z. 6, 38) | `python:3.12-alpine` in beiden Stages | `Dockerfile:2,22` |
| D4 | niedrig | `DOMAIN`-Default `mintfv.example.com` (Z. 86) | Default `localhost` | `app/config.py:10` |
| D5 | niedrig | `SMTP_FROM`-Default `${SMTP_USER_PROVIDER}` (Z. 89) | Default `noreply@localhost` (bzw. `noreply@{DOMAIN}`) | `app/config.py:17-19,24` |
| D6 | niedrig | Benutzer-Hashing `pbkdf2:sha256` (Z. 153) | `generate_password_hash()` ohne Verfahrensangabe → Werkzeug-Default (nicht gepinnt) | `app/models.py:3,31-35` |
| D7 | ~~mittel~~ **erledigt** | Frontend: Grün `#2e7d32`, `max-width 1100px` (Z. 133, 138) | Live-CSS nutzt `#1b5e20`, Dark Mode, Container Queries, `1400–2200px`, Touch-Targets, Fluid Typography | Stand von Production übernommen und als `16a4b9b` committet; `selfservice/README.md` entsprechend korrigiert |
| D8 | mittel | MQTT-Account-Verwaltung als Funktion beschrieben (Z. 114–118) | Code existiert, aber ohne Tenant/Device ist sie nicht bedienbar; UI sagt „Tenant-Verwaltung … zukünftige Version“ | `app/mqtt/routes.py:63-71,86-88`; `templates/dashboard/overview.html:28` |

### 2.2 MQTT / ACL / Topics

| ID | Schwere | Doku-Aussage | Code / Realität | Beleg |
|---|---|---|---|---|
| D9 | **hoch** | Sensor-Rolle: `write umweltbox/{tenant}/{device}/#`, `read .../cmnd/{device}/#` (`03:243-249`, `service.py:182-186`) | Web-Flow übergibt **nie** `device_id`; jeder „Sensor“ landet im Else-Fallback `readwrite umweltbox/{tenant}/{username}/#`. Vom Audit als „Hohes Risiko: MQTT-ACL Fallback“ geführt. | `app/mqtt/routes.py:116-121`; `app/mqtt/service.py:204-211`; `blue-team-audit/REPORT…md` |
| D10 | mittel | `commands/{device}` (`03:248`, `02:101`) | Code verwendet `cmnd/{device}` (Tasmota-Konvention) | `app/mqtt/service.py:206` |
| D11 | mittel | `topic read $SYS/#` für Admin/Node-RED (`03:240,256`); Rolle `nodered` beschrieben (`03:251-257`, `models.py:106`) | Code gewährt nur `$SYS/broker/version`; `nodered` ist nur Kommentar, nicht im Formular und nicht in `add_acl_rules` | `app/mqtt/service.py:203,207,211`; `app/mqtt/forms.py:29-32` |
| D12 | mittel | Templates zeigen `umweltbox/{tenant}/#` für alle Rollen; Dashboard-Topic ohne `umweltbox/`-Präfix | ACL gewährt je nach Rolle andere Topics; angezeigtes Topic entspricht nicht der Realzahl | `app/dashboard/routes.py:7-11`; `templates/mqtt/credentials.html:36`; `templates/mqtt/overview.html`, `create.html` |

### 2.3 Meta-Doku (Zielbild vs. Ist)

| ID | Schwere | Doku-Aussage | Code / Realität | Beleg |
|---|---|---|---|---|
| D13 | **hoch** | Onboarding-Portal `/onboarding` mit Schuldaten-Formular, Auto-Approval, Tenant-ID-Generierung, Influx-/Grafana-Credentials, Config-Downloads (Tasmota/RPi/Telegraf), Live-Monitoring | **Nichts davon implementiert.** nginx kennt kein `/onboarding` und kein `/downloads`; keine Routen, keine Views. Produktion: 0 Tenants. | `docs/…/05_Onboarding_Prozess.md:38,45-63,69-71,116-125,127-193,248-254`; `nginx/conf.d/02-ssl.conf` |
| D14 | **hoch** | InfluxDB v2-API (`/api/v2/buckets`, `influx auth create`, Retention), Flux-Queries, `influx backup` | Stack läuft **InfluxDB 3 Core 3.8.0** (Port 8181, kein Web-UI): kein Flux, keine v2-Buckets-API; SQL/InfluxQL + `influxdb3`-CLI. `09` warnt korrekt, `02`/`05` nicht nachgezogen. | `docs/…/05:88-96,272-278,305`; `docs/…/02:73-74`; `docs/…/09:14`; `docker-compose.yaml` |
| D15 | mittel | „Onboarding-Portal“, „Admin-Interface“, „REST API Public Data Access“ als Komponenten | Nicht vorhanden. Selfservice hat nur Auth + (theoretische) MQTT-CRUD. | `docs/…/02:28-31,44-47,164-172` |
| D16 | niedrig | Audit-Status „Phase 1/3, Inventarisierung in Arbeit“ | 12 Interim-Dateien + konsolidierter Report liegen vor (lokal, gitignoriert) | `blue-team-audit/README.md:38-41`, `MASTERPLAN.md:276-278`, `REPORT…md` |

### 2.5 Infrastruktur / Skripte / CI (ergänzende Funde)

| ID | Schwere | Doku-/Skript-Aussage | Code / Realität | Beleg |
|---|---|---|---|---|
| D18 | hoch | „InfluxDB Admin Token wird automatisch beim ersten Start generiert“ | **Falsch.** Es gibt keinen Init, der `influxdb/tokens/admin.token` erzeugt; die Datei ist gitignoriert. Ein frischer Checkout kann `influxdb` nicht starten. | `env.example:96-99`; `docker-compose.yaml:356,361`; `.gitignore:45` |
| D19 | mittel | `curl … /influxdb/health` als validierter Health-Check | nginx-proxt `/influxdb/` **ohne Prefix-Strip** nach `http://influxdb:8181` → `/influxdb/health` wird 404. Die Playwright-Suite umgeht das bewusst und testet direkt `:8181`. | `nginx/conf.d/02-ssl.conf:150-162`; `tests/specs/influxdb.spec.ts:5-13`; `validate.sh:48`; `influxdb/README.md:158` |
| D20 | mittel | Grafana „Public Links (ohne Login)“, „Public Read-Only“ | `GF_AUTH_ANONYMOUS_ENABLED=false`; `grafana_auto_share.sh` existiert, um das manuell zu ändern | `docs/…/02:162,189`; `docker-compose.yaml:240`; `grafana_auto_share.sh:3-4` |
| D21 | mittel | „Sobald nginx läuft, holt Certbot automatisch ein echtes Zertifikat“; `mintfv.sh start` erstellt Dummy-Zert | `certbot` führt nur `renew` aus, kein initiales `certonly`; Dummy-Zert nur in `init`, nicht in `start`. Realer Weg: `./mintfv.sh request-cert`. | `README.md:66`; `certbot/SSL-SETUP.md:32-39`; `docker-compose.yaml:174-189`; `mintfv.sh:88-107,109-150,233-241` |
| D22 | mittel | `validate.sh` prüft Grafana mit `admin:admin` | Compose-Default ist `admingrafana` + Passwort aus Env | `validate.sh:38`; `docker-compose.yaml:238-239` |
| D23 | mittel | Externer MQTT-Zugang über `mintfv.peddy.net:1883` | Host publish nur **8883**; 1883/9001 sind `expose`-only und TLS-terminiert bei nginx | `nodered/README.md:113`; `mosquitto/README.md:87`; `docker-compose.yaml:99-102,408-410`; `nginx/stream.d/mqtt.conf:12-17` |
| D24 | mittel | `settings.js`-Kommentar: „LOADED FROM ENVIRONMENT!“ | `credentialSecret` ist literal im File enthalten; `NODE_RED_CREDENTIAL_SECRET` wird nie gelesen | `nodered/data/settings.js:24`; `docker-compose.yaml:491` |
| D25 | mittel | Drei konkurrierende ACL-Schemata: `commands/{dev}` (Doku), `cmnd/{dev}` (Python-Service), `umweltbox/de-hh-privat-peddy/{user}/commands/…` (Shell-Skript) | Dazu Live-ACL mit teils `tenant/…`, teils `umweltbox/…`. Kein einheitliches Modell. | `manage_mqtt_users.sh:61-70`; `app/mqtt/service.py:206`; `docs/…/03:248`; Produktion `mosquitto.acl` |
| D26 | niedrig | `mintfv.sh` verweist auf `config.yaml`, `nginx/conf/ssl.conf*`, `enable/disable-ssl` | Diese Dateien existieren nicht; SSL-Config ist immer `nginx/conf.d/02-ssl.conf`. Die Befehle sind wirkungslos. | `mintfv.sh:201-227,541`; `nginx/conf.d/` |
| D27 | niedrig | Stale Referenzen `mintfv.local`, hartcodierte Netzwerk-Namen `mintfv_mintfv-network`, `test_mqtt_pipeline_5levels.sh` | Compose-Projekt heißt in diesem Checkout `datenhalde` → Netz `datenhalde_mintfv-network`; Datei fehlt. | `setup_nodered_mqtt_user.sh:107`; `test_mqtt_pipeline.sh:611-612`; `tests/run-tests.sh:21`; `mintfv.sh:466` |
| D28 | niedrig | CI/E2E als „Full-Stack-Test“ | Playwright-`smoke` ist selbst-contained (`page.setContent`), testet den nginx-Container nicht; `e2e.yml` startet nur 8 Services und prüft Port 8080/:3000, die compose nicht published. | `tests/specs/smoke.spec.ts:3-7`; `.github/workflows/e2e.yml:18-26,38`; `ci.yml:91-93` |

**Positiv:** Alle Images in `docker-compose.yaml` sind auf konkrete Versionen gepinnt (kein `:latest`). Die Service-Tabelle in `README.md:5-26` ist vollständig (13 Services inkl. `certbot-init`; 12 davon laufen dauerhaft). UIDs, GID 2100, `read_only`+`tmpfs`, `cap_drop: ALL`, `no-new-privileges`, Healthchecks und `depends_on` entsprechen `AGENTS.md`.

### 2.6 Dokumentinterne Widersprüche (ohne Code-Bezug)

- **Status-Kennzeichnung fehlt:** `01:98` erklärt die Meta-Doku ausdrücklich als „Konzeptphase"; `02`, `05`, `09` lesen sich aber wie Ist-Beschreibungen. Daher stammen viele Drifts (D13–D15) daher, dass *Ziel* und *Realität* nicht gekennzeichnet sind. Empfehlung: klare Status-Banner („ZIELBILD – nicht implementiert") in 02/05/07/09.
- **InfluxDB-Datenbankname:** `grafana/README.md:58,99` → `mintfv`; `influxdb/README.md:56,179,188` → `mydb`; Meta-Doku → Buckets `umweltbox*`. Drei Varianten.
- **Feldnamen:** `02:71` `fields={value, lat, lon}` vs. `02:129-131` und `04:27-28` `latitude`/`longitude`.
- **Geo-Quelle:** `02:117` `getGeoCoordinates(parts[1],parts[2])` vs. `07:157-158` Registry-Lookup über `device_id` vs. `04:154` „einmalig bei Onboarding".
- **Backup-Verfahren:** `06:380` `influx backup` (in `09:385` selbst als veraltet markiert) vs. `09:14` `influxdb3`-CLI vs. `influxdb/README.md:130-148` tar des Datenverzeichnisses vs. `BACKUP.md:152-169` rsync.
- **Open Data vs. Datenschutz:** `01:22` „Alle Daten sind öffentlich" und `06:34` „keine personenbezogenen Daten" vs. `05:49` Ansprechperson (Name/E-Mail/Telefon), `05:61` Einverständnis-Checkbox und `07:514` Opt-Out für Standorte.
- **Secrets-Richtlinie:** `AGENTS.md:40` „Secrets live only in `.env` / `.env.smtp.password`" vs. `docs/TASMOTA_SETUP.md:24,60`, `mosquitto/README.md:74-75,88` und `zz_xx.txt` (Klartext-Passwörter).
- **CI-Status im Audit veraltet:** `blue-team-audit/interim/12_ast_linting.md:12-20` „kein Ruff/Mypy im CI" vs. `ci.yml:23-29` (beides läuft).
- **Branch-Protection-Checknames:** `.github/BRANCH_PROTECTION.md:37` `CI / lint & type-check` vs. tatsächlicher Job-Name `Python lint & type-check` (`ci.yml:11`).
- **Dokument-Brüche:** `mosquitto/README.md:44,119-122` Self-Links/fehlendes Kapitel; `05:258-270` defektes Markdown; `grafana/provisioning/alerting/README.md:64` referenziert nicht vorhandene Datei.

### 2.7 Weitere Beobachtungen

- **D17 (kritisch, Secrets):** Die **versionierte** Datei `zz_xx.txt` enthält im Klartext `Password1 Hallenbad23` (WLAN) und `MqttPassword uwbox23pw` / `MqttUser de-hh-mintfv-uwbox23`. Die unversionierte Duplikat-Datei `mintfv.peddy.net:` im Repo-Root hat denselben Inhalt (Copy/Paste-Artefakt). Das Blue-Team-Audit behauptet in `11_secrets_hygiene.md:47-52` bzw. F101 „keine Hardcoded Secrets" – das ist damit widerlegt. **Empfehlung:** Datei entfernen, Passwörter am Gerät und im Broker rotieren (Entfernen aus Git reicht nicht, sie bleiben in der Historie), danach `git-secrets`/`gitleaks` im CI ergänzen. Löschung/Rotation nur nach Bestätigung, da produktive Zugangsdaten betroffen sind. **Entscheidung 2026-11-19: keine Änderung** – Finding bleibt als akzeptiertes Risiko dokumentiert.
- **Totcode/unbenutzt:** `_generate_password()` (`mqtt/routes.py:54-57`), `list_mqtt_users()` (`mqtt/service.py:162-166`), `passlib`-Dependency (nie importiert).
- **Tests:** 9 Unit-Tests, ausschließlich Health/Mail/Migration. Keine Tests für Routes, Auth-Flows, MQTT-Service oder ACL-Logik. CI testet nur Ruff/Mypy + Playwright-Smoke (kein pytest).
- **Auth-Kleinigkeit:** `next`-Redirect-Schutz prüft nur `startswith("/")`; `//host/...` würde durchgehen (`auth/routes.py:151`).

---

## 3. Produktive Laufzeit (mintfv.peddy.net)

**Container (alle up, 12 Stück):**

| Service | Image | Status |
|---|---|---|
| nginx | `nginx:1.29.4-alpine` | healthy, 80/443/8883 |
| mosquitto | `eclipse-mosquitto:2.0.22` | healthy |
| mosquitto-reload | lokal gebaut | up |
| mosquitto-admin | `eclipse-mosquitto:2.0.22` | up |
| selfservice | lokal gebaut | healthy (13 h) |
| influxdb | `influxdb:3.8.0-core` | healthy, 8181 |
| grafana | `grafana/grafana:12.3.1` | healthy |
| nodered | `nodered/node-red:4.1.2` | healthy |
| certbot | `certbot/certbot:v5.2.2` | healthy |
| smtp-relay | `ghcr.io/devture/exim-relay:4.99.1-r0-2` | healthy |
| mcp-grafana | `grafana/mcp-grafana:0.14.0` | up |
| decap-cms | `itsmejoeeey/docker-decap-cms-standalone:3.0.9` | healthy |

**Git/Deploy:** Zum Zeitpunkt der Analyse lagen Produktion und Repo auf `e1b95a3`, Produktion zusätzlich mit einer uncommitteten CSS-Änderung (236+/26−), die exakt im laufenden Container aktiv war (md5 host == container). Der Stand wurde per SCP übernommen, per md5 verifiziert und als `16a4b9b` (`style: improve selfservice accessibility and responsiveness`) committet. **Produktion läuft jetzt einen Commit hinter dem Repo** – beim nächsten Deploy wird der CSS-Stand identisch, sofern das Image neu gebaut wird.

**Datenbank:** `users=2` (beide `role=user`, verifiziert, `tenant_id=NULL`), `tenants=0`, `mqtt_accounts=0`, `devices=0`, Alembic-Revision `001_initial`.

**mosquitto.acl:** manuell gepflegt. Mischt zwei Schemas:
- Alt: `tenant/{tenant-a,b,c}/…` mit `commands/{device}/#`
- Neu: `umweltbox/de-nrw-rs-koeln/…`, `umweltbox/de-be-ag-klima/…`
- Zusätzlich `user healthcheck`, `user master-admin` (readwrite `#`)

**nginx:** Locations `/grafana/`, `/nodered/`, `/influxdb/`, `/selfservice/`, `/cms/`, `/auth`, `/callback`, `/assets/`. Keine `/onboarding`-, `/downloads`- oder Public-API-Route. `selfservice_general` = 5 r/s (deckt sich mit README).

**Fazit Laufzeit:** Der Selfservice wird aktuell effektiv nur als Login-/Registrierungsfront genutzt. Die gesamte Tenant-/MQTT-Geschäftslogik ist „verbaut, aber nicht in Betrieb“.

---

## 4. Was bereits übereinstimmt (keine Korrektur nötig)

- Service-Liste und interne Ports in `README.md` ↔ `docker-compose.yaml` ↔ `docker ps`.
- InfluxDB 3 Core, Port 8181, kein Web-UI, Admin-Token-Datei (auch `AGENTS.md`, `09`).
- UIDs/GID 2100, `read_only`+`tmpfs`, `cap_drop: ALL`, `no-new-privileges`.
- Germanische Selfservice-Routen (`/registrieren`, `/anmelden`, `/passwort-vergessen`, `/verifizierung-erneut-senden`, `/passwort-aendern`).
- MQTT-Passworthash-Format `$7$101$<salt>$<hash>`; `fcntl.flock()`-Schutz; reload.trigger + SIGHUP-Sidecar.
- Token-Gültigkeiten 24 h / 1 h; E-Mail over internen `smtp-relay:8025`.
-entrypoint: `db stamp head` (nur bei DB ohne alembic_version) + `db upgrade`, dann gunicorn.

---

## 5. Fachlichkeiten Selfservice – Zielbild vs. Ist

Aus den Dokumenten (02/03/05/09) lässt sich folgendes gewünschtes Fachmodell ableiten. Stand 2026-11-19: **F1–F3 und F8 sind umgesetzt** (Entscheidung: Admin-Freigabe statt Auto-Approval).

| Nr. | Fachlichkeit | Ziel (Doku) | Umsetzungsstand | Offen |
|---|---|---|---|---|
| F1 | Tenant anlegen, Tenant-ID nach `03` | zentraler Onboarding-Schritt | **umgesetzt**: `/selfservice/tenant/beantragen`, ID `de-{bl}-{schultyp}-{name}` inkl. Kollisionssuffix, Status `pending` | Bearbeitung der Stammdaten; Groß-/Kleinschreibung der ID |
| F2 | Device-Registry (Tasmota/RPi/Telegraf) | Geräte-Registrierung mit Standort | **umgesetzt**: CRUD unter `/selfservice/tenant/.../geraete/...`, Verknüpfung mit MQTT-Account | Standort pro Gerät (lat/lon) noch am Tenant |
| F3 | MQTT-Accounts rollen-/gerätegerecht | admin / sensor / nodered / privat | **umgesetzt**: Rollen admin/sensor/nodered, `device_id` aus F2, Fail-Closed bei unbekannter Rolle/fehlendem Gerät, Topic-Anzeige korrigiert | Privatpersonen-Sondermodell (`03:52-55`) noch nicht |
| F4 | Verbindungsdaten / Tasmota-Konfig | Config-Download pro Gerätetyp | **umgesetzt (Tasmota):** `tasmota_config.txt` + QR aus dem einmaligen POST; FullTopic `umweltbox/%topic%/%prefix%/`; Sensor-ACL an Spec angepasst | RPi-/Telegraf-Configs, Live-Abnahme mit Test-Tenant |
| F5 | Multi-Step-Onboarding-Wizard | 4 Schritte laut `09:408-429` | nur Einzelformen (F1/F2/F3) | Wizard, Auto-Approval-Option |
| F6 | InfluxDB-/Grafana-Zugang provisioning | Tokens/Buckets/Dashboards pro Tenant | fehlt; Doku teils auf v2/Flux-Stand | **auf InfluxDB 3 Core umschreiben** (keine Buckets-API wie v2) |
| F7 | Live-Verifikation erster Datenpunkt | Portal zeigt MQTT/Influx/Grafana-Status | fehlt | optional, nach Datenmodell geklärt |
| F8 | Admin-Rolle & Freigabe-Workflow | Admin-Interface | **umgesetzt**: `admin_required`, Freigabe/Suspendierung, Admin-Navigation | Rollenverwaltung (User→Admin) nur via DB |
| F9 | Doku & UX auf Stand | – | **umgesetzt**: Doku-Korrekturen, Statusbanner, CSS-Commit `16a4b9b`, 16 neue Tests | – |

**Reihenfolge war:** F9 → F1+F2+F3+F8 (abgeschlossen) → offen: F4/F5 → F6/F7.

---

## 6. Nächste Schritte

1. **Deploy:** Produktion liegt einen Commit zurück (`e1b95a3` → `16a4b9b` + Feature-Commit). Nach dem Deploy erneut abgleichen.
2. **Akzeptiertes Risiko:** `zz_xx.txt` / `mintfv.peddy.net:` bleiben unverändert (Entscheidung 2026-11-19); Finding D17 bleibt dokumentiert.
3. **Doku-Rest:** ACL-Details in `03` (`cmnd` vs. `commands`, `$SYS`) und InfluxDB-v2-Beispiele in `05` sind weiterhin nur teilweise korrigiert.
4. **Nächste Fachlichkeiten (Bedarf klären):** F4 Tasmota-Config-Download umgesetzt; offen bleiben F5 Wizard, F6 InfluxDB-3-Zugang, F7 Live-Verifikation, Privatpersonen-Modell aus `03:52-55`.

---

## 7. Nachtrag 2026-11-26: `mqtt-acl-haertung`

Der OpenSpec-Change `mqtt-acl-haertung` ist umgesetzt und archiviert (`openspec/changes/archive/2026-11-26-mqtt-acl-haertung/`); die Anforderungen stehen nun dauerhaft in `openspec/specs/mqtt-access-control/spec.md`. Gegenüber Abschnitt 2 und 3 ergeben sich folgende Live-Fakten:

| Punkt | vorher | jetzt |
|---|---|---|
| `de-hh-mintfv-uwbox02` | `topic write #` und `topic read #` | gescopt wie uwbox23: `write umweltbox/de-hh-mintfv-uwbox02/#`, `read .../cmnd/#`, `read $SYS/broker/version` |
| `mcp-admin-user` | `readwrite #`, in ACL und Passwortdatei | entfernt (kein bekannter Verwender, keine Verbindungen in 30 Tagen Logs) |
| `nodered-writer` | `readwrite #` | `read umweltbox/#` (der Flow hat keine `mqtt out`-Knoten) |
| `mosquitto.acl` | Modus `666` | Modus `660`, Besitz `2003:2100` (Selfservice und Host-Skript in GID 2100 schreiben weiter) |
| Testidentität | – | `mintfv-smoketest` mit vier gescopten Regeln; Credentials nur in `.env` auf `mintfv` |
| Smoketest | nur self-contained Playwright-Seite | `tests/mqtt-acl-smoke.sh`: statische ACL-Prüfung, MQTT-Round-Trip in `smoketest/…`, InfluxDB-Canary auf uwbox23 |

Verifiziert: Abschluss-Smoke `SMOKE_OK`, uwbox23-Daten unverändert und aktuell, einzige verbleibende ungescopte Regel ist `master-admin`. Backups liegen unter `mosquitto/config/backups/*-20261126-191357` (Modus 640).

Weiterhin offen: D25 – die Topic-Schemata `tenant/…` gegenüber `umweltbox/…` sowie `cmnd` gegenüber `commands` sind **nicht** vereinheitlicht. Ebenso offen bleiben F5–F7 und das Privatpersonen-Modell aus `03:52-55`. Produktion läuft unverändert auf `e1b95a3`; der lokale Branch `openspec` ist 6 Commits voraus.

---

## 8. Nachtrag 2026-11-26: F6 – InfluxDB-3-Doku

Der OpenSpec-Change `influxdb3-doc-alignment` gleicht die Dokumentation an den produktiven Stand an; es findet **keine Laufzeitänderung** statt. Live-Befunde:

| Punkt | Doku vorher | Ist |
|---|---|---|
| Query-Sprache | Flux / v2-API | SQL/InfluxQL über HTTP-API oder `influxdb3`-CLI; InfluxDB 3 Core unterstützt kein Flux |
| DB-Name | `mydb`, `umweltbox*` | produktiv `mintfv`; `umweltbox` existiert als separate Alt-DB mit gleichnamiger Tabelle |
| Measurement | `umweltbox` (Zielbild) | `sensors` in `mintfv`, Tags `tenant_id`/`device_id`/`category`/`sensor_type`, Field `value` |
| Downsampling/Retention | vier Buckets, Flux-Tasks | keine Plugins, keine Trigger, keine Aggregate; keine Retention konfiguriert |
| Tokens | Tokens/Buckets pro Tenant | `influxdb3 create token` kennt nur `--admin`; kein Tenant-Provisioning |
| Backup | `influx backup`, tar/rsync/CLI widersprüchlich | Dateisystem-Snapshot von `influxdb/data/`; `influxdb3` hat kein `backup`-Subkommando, `query`/`write` nur für logische Exporte |
| Grafana | `mintfv-dashboard.json` mit Flux | Dashboard scheiterte am leeren Titel und wurde nie geladen; der Change `flux-beispiele-bereinigen` repariert die Struktur und stellt alle Queries auf SQL um |

Die Meta-Dokus `04`, `05`, `06`, `09`, `influxdb/README.md`, `grafana/README.md`, `README.md` und `BACKUP.md` wurden entsprechend markiert bzw. korrigiert; ein ausführbares SQL-Beispiel steht in `04_InfluxDB_Schema.md`. Weiterhin Zielbild und nicht umgesetzt bleiben F5 Wizard, F6 Retention/Downsampling und Token-Provisioning, F7 Live-Verifikation sowie das Privatpersonen-Modell; F4 ist für Tasmota umgesetzt.

---

## 9. Nachtrag 2026-11-26: Flux-Beispiele bereinigt

Der OpenSpec-Change `flux-beispiele-bereinigen` hat alle ausführbaren Flux-Beispiele entfernt oder in SQL umgeschrieben:

- **Gelöscht:** die Flux-Task-/Downsampling-Beispiele in `04` und `06` (inkl. `_tasks`-Monitoring), Prompt 3.1 und Template 2 in `09`.
- **Auf SQL umgestellt:** die Abfragebeispiele in `04`, alle fünf Kartenbeispiele in `07` (mit neuem Statusbanner), die Prompt-Texte in `09`, der Architekturgraph in `02` und die Vergleichstabelle in `08`.
- **Grafana:** `mintfv-dashboard.json` hatte Titel/UID unter `dashboard` verschachtelt und wurde deshalb nie provisioniert („Dashboard title cannot be empty"). Die Datei wurde auf Top-Level-Struktur korrigiert und ihre fünf Queries auf `rawSql` umgestellt. Die Tenant-Variable nutzt jetzt `$__timeFilter(time)` statt eines 90-Tage-Fensters (Parquet-Dateigrenze in 3 Core).

Live verifiziert: Dashboard in der Grafana-API mit `uid=mintfv-umweltbox-uebersicht` sichtbar (HTTP 200), vier SQL-Targets und die Tenant-Variable vorhanden, keine Provisionierungsfehler; die Panel-Abfrage liefert aktuelle Werte aus `sensors`.

Offen bleibt weiterhin echtes Downsampling/Retention (keine Plugins, keine Trigger) – es ist Zielbild und nicht implementiert.

---

## 10. Nachtrag 2026-11-26: F4 – Tasmota-Config-Download

Der OpenSpec-Change `f4-tasmota-config-download` (archiviert unter `openspec/changes/archive/2026-11-26-f4-tasmota-config-download/`, Anforderungen dauerhaft in `openspec/specs/device-config-download/spec.md`) ergänzt den Config-Download für Tasmota. Er bleibt bewusst auf diesen Gerätetyp beschränkt; `rpi` und `telegraf` sind nicht enthalten.

| Punkt | vorher | jetzt |
|---|---|---|
| Config-Datei | nicht vorhanden | `tasmota_config.txt` mit einer `Backlog0`-Zeile, erzeugt im selben authentifizierten POST wie die Once-Credentials |
| Passwort | nur in der Once-Seite | zusätzlich in Datei/QR, aber nicht gespeichert, nicht geloggt und nicht per GET erneut abrufbar |
| QR-Code | nicht vorhanden | clientseitig aus derselben Zeile erzeugt, keine neue Python-Abhängigkeit |
| FullTopic | `05` widersprüchlich (`%prefix%/%topic%/`), Live `umweltbox/%topic%/%prefix%/` | verbindlich `umweltbox/%topic%/%prefix%/` mit `Topic {tenant}/{device}`; `05` korrigiert |
| Sensor-ACL (Code) | `read umweltbox/{tenant}/cmnd/{device}/#` | `read umweltbox/{tenant}/{device}/cmnd/#`, wie von `mqtt-access-control` bereits gefordert |
| Geräteverknüpfung | `Device.mqtt_account_id` blieb bei der Account-Anlage leer | wird gesetzt; doppelte Verknüpfungen werden abgelehnt |

Verifiziert: 44 Unit-Tests in `selfservice/tests`, `ruff`/`mypy` und die Playwright-Suite `selfservice` (7/7) gegen einen lokalen Docker-Stack, inklusive Dateiname, Dateiinhalt und QR-Quelle des Downloads. Der Produktiv-Deploy erfolgte am 2026-11-26 auf `f6c23b8`: Selfservice-Image neu gebaut, nginx per SIGHUP reloaded, `/selfservice/health`, `/selfservice/anmelden` und das statische QR-Asset liefern 200, `./tests/mqtt-acl-smoke.sh` → `SMOKE_OK`. Die manuell gepflegten ACL-/Passwd-Dateien sind per md5 unverändert (Modus 660), die DB hat weiterhin 0 Tenants/Devices/Accounts. Die Abnahme an einem echten Test-Tenant steht aus.

---

## 11. Nachtrag 2026-11-26: InfluxDB nach Container-Neustart nicht gestartet

Nach `./mintfv.sh stop` (`docker compose down`) und anschließendem Start blieb `mintfv-influxdb-1` in einer Restart-Schleife; Grafana, Node-RED, Selfservice, nginx und weitere Dienste blieben im Status `Created`.

**Ursache:** `docker-compose.yaml` setzte für InfluxDB `ulimits.nofile` auf `soft 512 / hard 1024`. InfluxDB 3 Core baut beim Start den Table-Index-Cache aus allen Snapshots auf; unter `influxdb/data/mintfv-node-0/snapshots/` lagen inzwischen **578** `*.info.json`-Dateien. Der Start brach beim Initialisieren des Write Buffers mit `Too many open files (os error 24)` ab. Es war kein Daten- oder Tokenproblem – der Host erlaubt `ulimit -Hn 524288`.

| Punkt | vorher | jetzt |
|---|---|---|
| `nofile` (InfluxDB) | soft 512 / hard 1024 | soft 4096 / hard 8192 (Commit `8c47b6f`) |
| InfluxDB | Restart-Schleife | healthy, interner `/health` = `OK` |
| Abhängige Dienste | `Created` | alle Up/healthy nach `docker compose up -d` |

Behoben durch Neuerstellen des Containers mit den neuen Limits, anschließend `docker compose up -d` und nginx-SIGHUP. Verifiziert: Selfservice via nginx `200`, Grafana `302` (Login-Redirect), `./tests/mqtt-acl-smoke.sh` → `SMOKE_OK` mit 15 InfluxDB-Punkten/30 min. Die Snapshot-Zahl wächst weiter; das neue Limit schafft deutlichen Puffer, die Snapshot-/Retention-Entwicklung bleibt aber zu beobachten.

Der Neustart selbst war ordnungsgemäß: `./mintfv.sh stop` entspricht `docker compose down`, `./mintfv.sh start` entspricht `docker compose up -d`. Er war lediglich der Auslöser, weil danach das alte `nofile`-Limit auf die inzwischen 578 Snapshot-Dateien traf.

---

## 12. Nachtrag 2026-11-27: Smoketest-Ergebnisse per MQTT

`tests/mqtt-acl-smoke.sh` und `.github/workflows/mqtt-smoke.yml` veröffentlichen Ergebnisse nicht mehr ausschließlich lokal, sondern per MQTT unter `smoketest/mintfv-smoketest/results/prod` (manueller Lauf auf `mintfv`) bzw. `.../results/ci` (GitHub-Action auf dem isolierten Runner). Die gescopte Identität `mintfv-smoketest` darf nur unter `smoketest/mintfv-smoketest/#` schreiben.

- Die GitHub-Action nutzt dafür genau zwei Secrets, `MQTT_SMOKE_USER` und `MQTT_SMOKE_PASS`, mit dieser Identität. Das ist eine bewusste, eng begrenzte Ausnahme von der bisherigen Regel „keine neuen GitHub-Secrets"; sie ist in `AGENTS.md` dokumentiert. Ein Admin-Token oder SSH-Zugriff aus GitHub Actions gibt es weiterhin nicht.
- `nodered-writer` besitzt zusätzlich `read smoketest/mintfv-smoketest/results/#` und weiterhin keine MQTT-Schreibrechte. Die Produktions-Änderung lief über den Selfservice-Pfad mit Backup (`mosquitto/config/backups/mosquitto.acl.bak-20261127-203326`) und anschließendem Reload.
- Node-RED validiert die Nachrichten und schreibt in `mintfv`/`smoketest_results`. Jeder Punkt trägt `source=prod` oder `source=ci`; CI-Punkte zusätzlich `run_id`, `sha` und `ref`. Fehlschläge werden als `ok=0` für Prüfung und `overall` veröffentlicht.
- Das provisionierte Dashboard `mintfv-smoketest` (UID `mintfv-smoketest`) filtert über die Variable `source` (Default `prod`) und zeigt Runner-Läufe in einem eigenen CI-Panel. Die Grafana-API liefert 200 für die UID.
- Verifiziert: echter Push-Lauf `46066561520` erzeugte vier Punkte mit `source=ci`, `run_id`, `sha`, `ref`; der manuelle Lauf erzeugte vier Punkte mit `source=prod`; `./tests/mqtt-acl-smoke.sh` meldete `SMOKE_OK`. `sensors`, MQTT-ACLs bis auf die genannte read-Regel, nginx und InfluxDB-Token blieben unverändert.

Weiterführend: `11_Smoketest_Datenfluss.md` (Mermaid-Diagramm), `../../openspec/changes/archive/2026-11-27-ci-smoketest-results-ingest/` und `../../openspec/changes/archive/2026-11-27-smoketest-datenfluss-diagramm/`.

---

## 13. Nachtrag 2026-12-11: Sicherheits-Audit, Härtung und Netzwerksegmentierung

Sicherheits-Audit des Repos plus rein lesende Prüfung auf `mintfv.peddy.net` (`docker inspect`, `docker diff`, Dateirechte, offene Ports). Es wurden keine verdächtigen Container-Änderungen gefunden; nach außen sind nur 80/443/8883 offen.

**Umgesetzt und auf mintfv verifiziert:**

| Bereich | Befund | Maßnahme |
|---|---|---|
| `mcp-grafana` | ohne `cap_drop`, `no-new-privileges`, `read_only`, Limits | Security-Anchor, `read_only` + tmpfs, Limits |
| SMTP-Relay | `TLS_VERIFY: "may"` (Smarthost-Zertifikat ungeprüft) | `"yes"`; Testmail an IONOS mit `CV=yes` (TLS 1.3) |
| Grafana | Provisioning-Volume `rw` | `:ro` (Dashboards aus der DB bleiben editierbar) |
| Mosquitto | `max_packet_size 256 MB`, `max_connections -1` bei 64 MB RAM | 1 MB bzw. 100 Verbindungen |
| Selfservice | kein `ProxyFix` (Rate-Limits pro nginx statt pro Client), Cookies ohne `Secure`/`SameSite`, Open-Redirect-Bypass über `/\evil.com` | `ProxyFix(x_for=1, x_proto=1)`, Cookie-Härtung, `_safe_next_url()` |
| Decap CMS | Container lief als root | `user: "1000:1000"` (`node`), healthy, OAuth-Endpunkte unverändert |
| CI | keine Dependency-/Image-Scans | Job `security-scan`: `pip-audit`, `npm audit` (Tests, Node-RED), Trivy-Image-Scan |
| Host-Dateirechte | `.env`/`.env.smtp.password` 644, `selfservice.db` 644 | 600 bzw. 640 |

**Korrektur eines Fehlalarms:** Die anfängliche Meldung „TLS-Private-Key 777" betraf den Symlink (immer `lrwxrwxrwx`); die Key-Datei selbst ist `640`. Die Verzeichnisse `certbot/conf/live|archive` wurden von 775/755 auf 750 gesetzt.

Verifiziert mit `./mintfv.sh stop`/`start` (alle Dienste healthy), HTTPS-Endpunkten, MQTT-TLS, `./tests/mqtt-acl-smoke.sh` (`SMOKE_OK`), SMTP-Zustellung und Empfang der Testmail.

**Netzwerksegmentierung:** aktuell ein einziges Bridge-Netz `mintfv-network` für alles. Der Vorschlag (edge/data/mqtt/mail/mcp/egress mit Mitglieder-Tabelle und Umsetzungshinweisen) ist in [`02_Architektur_Uebersicht.md`](02_Architektur_Uebersicht.md#-security-konzept) dokumentiert und **noch nicht umgesetzt**.

**Weiter offen:** Least-Privilege-InfluxDB-Tokens (Grafana/Node-RED teilen einen Token), Rotation der Monitoring-/Default-Credentials, Entfernen von `mosquitto-admin`, Mosquitto-Config read-only, stärkere Passwort-Policy, Branch Protection aktivieren.

---

## 14. Nachtrag 2026-12-11: Netzwerksegmentierung umgesetzt

Die in Nachtrag 13 als Vorschlag dokumentierte Segmentierung ist über den OpenSpec-Change `netzwerk-segmentierung` umgesetzt:

| Netz | Subnetz | `internal` | Mitglieder |
|---|---|---|---|
| `mintfv-network` (edge) | `172.20.0.0/16` | nein | nginx, selfservice, grafana, nodered, decap-cms |
| `data` | `172.21.0.0/24` | ja | nginx, grafana, nodered, influxdb |
| `mqtt` | `172.22.0.0/24` | ja | nginx, nodered, mosquitto |
| `mail` | `172.23.0.0/24` | ja | grafana, selfservice, smtp-relay |
| `mcp` | `172.24.0.0/24` | ja | grafana, mcp-grafana |
| `egress` | `172.25.0.0/24` | nein | certbot, smtp-relay |

`certbot-init`, `mosquitto-admin` und `mosquitto-reload` laufen mit `network_mode: none`; `RELAY_FROM_HOSTS` wurde auf das Mail-Subnetz umgestellt.

Verifiziert auf mintfv: `docker compose config -q`; alle Dienste healthy nach `docker compose up -d` und nach `./mintfv.sh stop`/`start`; Endpunkte `/`, `/selfservice/health`, `/grafana/api/health`, `/nodered/`, `/auth` unverändert; MQTT-TLS `Verify return code: 0`; `./tests/mqtt-acl-smoke.sh` → `SMOKE_OK`; Testmail an `hugo@peddy.net` per TLS 1.3 mit `CV=yes` zugestellt und per Himalaya empfangen. Negativtests: `selfservice` → `influxdb`/`mosquitto` und `decap-cms` → `smtp-relay` nicht erreichbar; Positivtests: `nodered` → `influxdb`/`mosquitto`, `grafana` → `smtp-relay` erreichbar. Playwright: InfluxDB-Suite 5/5 (automatisch am Data-Netz), nginx-Security-Suite 19/19 (über HTTPS). Die Selfservice-Suite erreicht 6/7; der Invalid-Login-Test scheitert an Flask-WTFs strikter Referer-Prüfung, weil nginx `Host` ohne Port sendet, der Browser aber `https://nginx:8443` als Referer nutzt (in Produktion mit Port 443 nicht betroffen). Das wird bewusst als Test-Limitation akzeptiert: `proxy_set_header Host $http_host` wird nicht gesetzt, damit ein von außen vorgeschalteter Host-Header die Referer-Prüfung nicht umgehen kann.

---

## 15. Nachtrag 2026-12-11: nginx-Härtung

Über den OpenSpec-Change `nginx-haertung` (geplant, umgesetzt und verifiziert):

| Maßnahme | Umsetzung |
|---|---|
| Open Redirect | `map $host $redirect_host` in `00-security-maps.conf`; `01-http.conf` nutzt `$redirect_host`; fremde Hosts werden auf `mintfv.peddy.net` gemappt |
| `X-XSS-Protection` | aus `02-ssl.conf` entfernt (veralteter Header) |
| CSP | `map $uri $csp_policy`: strikte Basis ohne `unsafe-inline`/`unsafe-eval`; Ausnahmen für Grafana, Node-RED, Decap CMS und OAuth-Routen |
| OCSP-Stapling | **nicht** gesetzt: Let's Encrypt entfernt OCSP-URLs seit 07.05.2025 und schaltete Responder am 06.08.2025 ab; Revocation läuft über den CRL-Distribution-Point (`http://yr1.c.lencr.org/40.crl`) |
| MQTT-Stream | `error_log` auf `warn`, `ssl_handshake_timeout 10s` |

Verifiziert auf mintfv: `nginx -t` ohne Warnung, HUP-Reload, Root-CSP ohne `unsafe-inline`/`unsafe-eval`, Grafana-CSP mit Ausnahme, Redirect mit `Host: evil.example` → `Location: https://mintfv.peddy.net/`, kein `X-XSS-Protection`-Header, CRL-Distribution-Point im Zertifikat. Playwright: nginx-Suite 20/20 (neuer Host-Header-Test), Grafana 7/7, Node-RED 6/6, Selfservice 6/7 (bekannte Referer-Limitation aus Nachtrag 14).

---

## 16. Nachtrag 2026-12-11: Selfservice-Härtung

Über den OpenSpec-Change `selfservice-haertung`:

| Maßnahme | Umsetzung |
|---|---|
| Atomare Zugangsdaten | `mqtt/service.py`: ein `LOCK_EX` über Read-Modify-Write (`os.open(O_CREAT\|O_RDWR)` + `fdopen("r+")`), statt getrenntem `LOCK_SH`/`LOCK_EX`; `a+` würde Schreiben anhängen |
| Ehrliche Erfolgsmeldung | `change_mqtt_password` liefert `bool`; `mqtt/routes.py` zeigt bei unbekanntem MQTT-User einen Fehler statt Credentials |
| Doppelte Registrierung | `IntegrityError` wird abgefangen, `rollback()` und Formularfehler am E-Mail-Feld (kein 500) |
| Mail-Escaping | `display_name` wird mit `html.escape()` in Verifikations- und Reset-Mails eingebettet |
| Passwortlänge | Registrierung, Reset und Passwortänderung verlangen mindestens 12 Zeichen (MQTT-Passwörter bleiben bei 8) |

Lokal verifiziert: `ruff check`, `mypy` und 57 Unit-Tests grün, inklusive neuem Parallelitäts-, Escaping-, Registrierungs- und Fehlermeldungstest. Auf mintfv nach dem Deploy geprüft: `/selfservice/health`, Anmelden und Registrieren 200, MQTT-TLS verifiziert, `./tests/mqtt-acl-smoke.sh` → `SMOKE_OK`, Playwright-Suite `selfservice` 6/7 (bekannte Referer-Limitation aus Nachtrag 14).

---

## 17. Nachtrag 2026-12-12: Umsetzungen nachträglich in OpenSpec überführt

Über den OpenSpec-Change `umgesetzte-haertung-nachziehen` wurden bereits vorhandene Maßnahmen in Specs erfasst (ohne Code-Änderung):

- `container-runtime-hardening`: mcp-grafana mit `no-new-privileges`, `cap_drop: ALL`, `read_only`, tmpfs und Limits; decap-cms als `1000:1000`; Grafana-Provisioning `:ro`.
- `transport-session-hardening`: SMTP `TLS_VERIFY: "yes"`, Mosquitto `max_connections 100`/`max_packet_size 1048576`, ProxyFix und sichere Session-Cookies.
- `ci-quality-gates`: `permissions: contents: read` in CI/E2E/MQTT-Smoke sowie `security-scan` mit pip-audit, npm audit und Trivy (SHA-gepinnt).
- `backup-protection`: Verschlüsselungs- und Zugriffsregeln in `BACKUP.md`.

Verifiziert gegen `docker-compose.yaml`, `mosquitto.conf`, Selfservice-Konfiguration, Workflows und den laufenden Containern auf mintfv (`id` = `uid=1000(node)`, mcp-grafana `read_only`/`cap_drop`). Letzter CI-Lauf: grün.

---

## 18. Nachtrag 2026-12-12: Verbleibende Themen für Folge-Sessions

Stand: `refactorPED`; der Change `influxdb-least-privilege-tokens` ist umgesetzt, verifiziert und archiviert. Es gibt keine aktiven Changes; 16 Specs sind validiert.

| Thema | Kurze Erläuterung |
|---|---|
| InfluxDB-Least-Privilege-Tokens | **Umgesetzt, verifiziert und archiviert** als `2026-12-12-influxdb-least-privilege-tokens`; Spec `influxdb-token-management` in den Hauptspezifikationen. Benannte Tokens `mintfv-grafana`, `mintfv-nodered`, `mintfv-setup` in `.env`, `validate.sh` ohne Token. InfluxDB 3 Core kennt weiterhin nur Admin-Tokens (`*:*:*`) – keine erzwungenen Read-/Write-Scopes; Rotation/Widerruf in `influxdb/README.md`, Operator-Token `_admin` bleibt erhalten. |
| Klartext-Credentials in Skripten | `validate.sh` enthält `monitoring` / `monitor2024!` und `admin:admin`; `tmp/test-acl.sh` dasselbe MQTT-Passwort; `grafana_auto_share.sh` nutzt `admin` als Default. Auf Env-Variablen umstellen und Monitoring-Passwort rotieren. |
| Mosquitto-Betrieb | Broker mountet `mosquitto/config` `rw`; `mosquitto-admin` läuft dauerhaft mit rw-Mount auf die Passwd-Datei, obwohl der Selfservice die Verwaltung übernimmt. Config `ro`, Admin-Container entfernen oder profile. |
| Actions per SHA pinnen | `checkout@v7`, `setup-python@v7`, `setup-node@v7`, `upload-artifact@v7` sind bewegliche Tags; nur Trivy ist SHA-gepinnt. |
| Exakte Dependency-/Image-Pins | `selfservice/requirements.txt` nutzt Wildcards (`Flask==3.1.*`), `python:3.12-alpine` ist ein floating Tag. Lockfiles/Digests nötig. |
| Node-RED-Diagnostics | `diagnostics.enabled: true` und `functionExternalModules: true` in `settings.js`; nur deaktivieren, wenn die Flows es nicht brauchen. |
| Branch Protection | `.github/BRANCH_PROTECTION.md` beschreibt die Empfehlung; GitHub meldet „Branch not protected". Umsetzung nur in der GitHub-Admin-UI durch den Benutzer. |
| MFA für Admin-Oberflächen | Verfügbarkeit für Grafana/Node-RED klären; falls vorhanden, für Admin-Konten aktivieren. |
| `mosquitto/config/backups/` auf mintfv | Untracked Backup-Verzeichnis; Aufräumen nur mit Freigabe des Benutzers, kein OpenSpec-Thema. |

**Update 2026-12-12 (InfluxDB-Tokens):** Der archivierte Change `influxdb-least-privilege-tokens` ersetzte den gemeinsamen breiten Token durch drei zweckgebundene, einzeln rotierbare Admin-Tokens. `validate.sh` prüft den auth-freien internen Health-Endpoint per `docker compose exec influxdb` ohne Token (der nginx-Pfad `/influxdb/health` ist nicht auth-frei). InfluxDB 3 Core 3.8.0 unterstützt keine Resource-Tokens; die Trennung ist organisatorisch, nicht rechtebegrenzend. Details und Rotationsprozedur: `influxdb/README.md`; Operator-Token `_admin` wird nie widerrufen.

**Zurückgestellt:** Branch-Filter für `mqtt-smoke.yml` (`on: push` auf alle Branches) – bewusst vorerst nicht umgesetzt.

**Akzeptiert:** Selfservice-E2E 6/7 – der Invalid-Login-Test scheitert an der strikten Referer-Prüfung im Test-URL mit Port 8443; keine Änderung an `proxy_set_header Host` (siehe Nachtrag 14).

**Ablage für neue Sessions:** Die offenen Themen stehen hier; allgemeine Regeln und Abläufe in `AGENTS.md`, aktive Changes in `openspec/changes/`, übernommene Anforderungen in `openspec/specs/`. Ein Handoff-Prompt sollte nur Domain-Fakten, Commit-Stand und einen Verweis auf diesen Nachtrag enthalten.

---

## 19. Nachtrag 2026-12-17: Tenant-Migration, Workshop-Test und Betriebsnachweise

Aktiver Change: `tenant-zentriertes-identitaetsmodell`. Task 7.1 ist nach Ergänzung der
Tenant-Admin-Anleitung, dem datierten uwbox01-Protokoll und einem erneuten
ACL-/Influx-Canary abgeschlossen. Die neue Betriebsanleitung steht in
`14_Migration_Betriebsanleitung.md`; das Betreiber-Review wurde am 18.12.2026
freigegeben und Task 7.2 damit abgeschlossen.

### Live-Ist-Stand auf mintfv

Alle Compose-Dienste sind healthy; `/selfservice/health` liefert `{"status":"ok"}`,
Root und Node-RED antworten mit HTTP 200, Grafana mit dem erwarteten Redirect 302. Der
Checkout entspricht `refactorPED`/`ef33bd2`; das untracked Verzeichnis
`mosquitto/config/backups/` wurde nicht verändert.

| Gerät | Nachgewiesener Stand |
|---|---|
| uwbox01 | Selfservice-Tenant `de-hh-privat-peddy`, neuer Sensor-Account und korrekt begrenzte ACL; erfolgreiche Mosquitto-Verbindungen mit der neuen Identität. 864 InfluxDB-Punkte im 24-Stunden-Fenster bis `2026-12-17T15:44:50.130`. Backfill aus Nachtrag/Datei 13: 235.980 Punkte. Dashboard filtert auf den neuen Tenant und `device_id=uwbox01`. |
| uwboxsebo | Am 15.12. im Workshop auf `de-sh-privat-sebo.uwboxsebo` umgestellt; nach anfänglichen `not authorised`-Meldungen erfolgreiche Verbindungen und 669 Punkte unter dem neuen Tenant zwischen `2026-12-15T15:34:30.537` und `2026-12-15T17:47:54.360`. Das Ende des Datenflusses ist erwartbar, weil das Gerät noch nicht dauerhaft vor Ort installiert ist. Kein Beginn der Monats-Dauerbeobachtung. |
| uwbox22 / uwbox23 / uwbox02 | Weiterhin aktuelle Punkte in der alten flachen Struktur; keine neuen tenant-zentrierten Geräteidentitäten. Die Tasks 7.4, 7.6 und 7.7 bleiben offen. |

Die reale Reihenfolge weicht damit vom ursprünglichen Plan ab: uwbox01 wurde vor dem
uwbox22-Aufbau migriert; uwboxsebo kam als Workshop-Test hinzu. Vor weiteren Cutovers
sind Spec und Tasks mit diesem Ist-Stand abzugleichen; uwboxsebo ersetzt keinen der
geplanten Tasks.

### Löschung des Testgeräts `test-test`

Auf ausdrücklichen Wunsch wurden das Selfservice-Gerät `test-test` und der Account
`de-sh-privat-sebo.test-test` über die Selfservice-Modelle und
`deprovision_mqtt_account()` entfernt. Gerät und Account sind in SQLite nicht mehr
vorhanden, aktive Passwd-/ACL-Referenzen sind 0, Mosquitto hat um 15:57:12 UTC per
SIGHUP neu geladen. Es gab keine InfluxDB-Punkte für `de-sh-privat-sebo/test-test` und
keine textuellen Referenzen in den vorhandenen Mosquitto-Backups. Tenant
`de-sh-privat-sebo` und `uwboxsebo` bleiben erhalten.

Anschließender Pflicht-Smoketest auf mintfv:

```text
PASS: ACL uwbox23
PASS: ACL uwbox01 (neu)
PASS: statische ACL-Prüfung
PASS: MQTT-Round-Trip
PASS: InfluxDB uwbox23 (18 Punkte)
PASS: InfluxDB uwbox01 (18 Punkte)
SMOKE_OK
```

### Verbleibende Konsistenz- und Testthemen

- `de-sh-privat-sebo` hat einen ACL-Block ohne aktiven Passwd-Eintrag;
  `de-hh-privat-peddy-sensor01` hat einen Passwd-Eintrag ohne ACL-Block. Keine
  case-insensitive Kollisionen. Bereinigung nur nach gesonderter Prüfung/Freigabe.
- `grafana/dashboards/uw-temp-humidity-all.json` filtert weiterhin mit
  `tenant_id ILIKE '%uw%'`; der neue Tenant `de-sh-privat-sebo` fällt dort heraus.
  Andere Dashboards, etwa `uwbox-temp-tau-feucht-c.json`, verwenden bereits den
  tenant-unabhängigen Filter `device_id LIKE 'uwbox%'`.
- Eine 7-Tage-InfluxDB-Aggregation scheiterte am Query-Dateilimit (432 Parquet-Dateien).
  Die Nachweise wurden mit 24-/72-Stunden-Fenstern geführt; produktive Limits wurden
  nicht verändert.
- Lokal grün: `ruff check selfservice`, `mypy` (42 Dateien) und 148 Selfservice-Unit-
  Tests. Python lokal 3.14.11, CI verwendet weiterhin 3.11.
- Task 9.2 bleibt offen: Der lokale Stack läuft nicht, `.env` fehlt. Ein alter
  ignorierter Selfservice-Report (8/8) und ältere Grafana-/nginx-Nachweise ersetzen
  keinen aktuellen Lauf auf HEAD mit dokumentierter BaseURL und separaten Reports.
- Task 9.3 bleibt offen: Unit- und Teilnachweise decken keine durchgehende frische
  private und institutionelle Tenant-Kette inklusive Registrierung, Freigabe,
  Einladung, Dashboard und Datenfluss ab.
- Task 9.5 bleibt offen: Ein dediziertes Prüfskript für den Abgleich der
  Selfservice-/InfluxDB-Tenants fehlt. Es muss bekannte Alt-IDs während des
  Rollback-Fensters als `LEGACY_ALLOWED` behandeln statt als Fehler.
- Task 7.8 verlangt weiterhin einen realen Geräte-Rollback; der dokumentierte
  InfluxDB-OOM-Recovery ist kein Ersatz. Task 7.9 kann frühestens nach der letzten
  Migration und einem Monat Dauerbetrieb abgeschlossen werden.

---

## 20. Nachtrag 2026-12-18: Planabgleich und Offline-Vorbereitung uwbox22

Proposal, Design, Migration-Spec und Tasks des aktiven Changes bilden nun den realen
Verlauf ab: uwbox01 wurde vorgezogen und ist abgenommen; uwbox22 ist vor den weiteren
produktiven Cutovers nachzuholen. Die Workshop-Inbetriebnahme von uwboxsebo ist als
Task 7.10 dokumentiert; die dauerhafte Migration mit Backfill, erneuter Abnahme und
Beginn der Dauerbeobachtung steht als Task 7.11 aus. Neuer Stand: **43/52 Tasks**.
`openspec validate --changes tenant-zentriertes-identitaetsmodell` läuft ohne Befund.

Für Task 7.4 wurde ausschließlich offline vorbereitet:

- `tests/mqtt-acl-smoke.sh` erkennt künftig `de-hh-mintfv.uwbox22` automatisch und
  ergänzt `uwbox22 (neu)` mit ACL- und InfluxDB-Prüfung. Ohne diesen ACL-Block bleibt
  das bisherige Laufverhalten unverändert.
- `11_Smoketest_Datenfluss.md` beschreibt die optionalen Canaries uwbox01/uwbox22.
- `14_Migration_Betriebsanleitung.md` enthält Zielidentitäten, Ausführungsvoraussetzungen
  und eine kleine Abnahmequery für uwbox22. Tasmota und produktive Konfiguration wurden
  nicht verändert.

Offene technische Voraussetzung bleibt die eigentliche Parallelbefüllung vom alten auf
den neuen Datenpfad. Der generische Node-RED-Parser versteht das Zielschema bereits;
ein Cross-Tenant-Topic-Alias benötigt dagegen eine geprüfte technische Identität und
ACL und wird nicht durch die normalen Selfservice-Rollen-ACLs automatisch abgedeckt.
Task 7.4 bleibt bis zum echten Aufbau und Datenflussnachweis offen.

Lokal grün: `bash -n` und `shellcheck -x` für den Smoketest, `ruff`, `mypy`, 148 Unit-
Tests sowie `git diff --check`.

---

## 21. Nachtrag 2026-12-18: Vollständiger Linter-Abgleich

Zwischenaufgabe: Prüfung des gesamten versionierten Codes mit minimalen Korrekturen.
Neben Ruff und mypy sind im Projekt Flake8 (mit `flake8-bugbear`), Pylint, Bandit,
`ruff format`, ShellCheck, Hadolint und Pyright vorhanden. Pyright ist mit Version
1.1.414 in `requirements-dev.txt` deklariert, in `pyrightconfig.json` auf Python 3.12
festgelegt und als CI-Schritt eingebunden. ESLint, yamllint und actionlint sind nicht
konfiguriert. Die GitHub-CI nutzt Ruff, Format-Check, mypy, Pyright, Flake8, Pylint,
Bandit, ShellCheck, Hadolint und pytest; die Docker-Lint-Stage nutzt zusätzlich
Ruff-Format, Flake8, Pylint und Bandit.

Ergebnisse: alle 62 Python-Dateien sind mit Ruff, Flake8 und Pylint (10,00/10) grün;
mypy bleibt auf dem bestehenden Selfservice-Umfang grün; Pyright meldet 0 Fehler;
Bandit meldet für App,
Migrationstool und das Grafana-Prüfskript keine Funde. ShellCheck (16 Skripte),
Hadolint (3 Dockerfiles), JSON/YAML-Parsing und Compose-Konfiguration sind grün.
`ruff format --check` meldet 28 formatierte Dateien, 149 Unit-Tests sind grün und
Playwright findet 53 Tests in 8 Suiten. Die 34 provisionierten Grafana-Queries bleiben
ausschließlich lesend.

Minimale Codeanpassungen:

- Importpfad und First-Party-Klassifikation für pytest/Ruff explizit konfiguriert;
  pytest-Fixture-Namen und ungenutzte Argumente/Variablen bereinigt.
- `requests` als ausdrückliche Abhängigkeit ergänzt. Grafana-Service und
  InfluxDB-Migrationstool nutzen es mit Timeouts, HTTP/HTTPS-Prüfung und Statuscode-
  Auswertung. Die InfluxDB-SQL-Abfragen sind jetzt über `params` parametrisiert.
- `math.isfinite`, `datetime.UTC` und ein optionaler Geräte-ID-Wert ersetzen
  problematische Konstrukte; die Grafana-Fehlerklasse bewahrt Nachricht und Status
  ohne eigenen `__init__`.
- Pylint-Konfiguration ergänzt bewusst gewählte Grenzwerte, Alembic-Ausnahmen und
  erlaubte migrierungsübliche Namen, statt diese Dateien auszuschließen.
- WTForms-Stub um `errors` ergänzt; dynamische SQLAlchemy-Konstruktoren und
 Rückreferenzen werden an den Aufrufstellen über `cast(Any, ...)` behandelt.
- Dockerfile: Healthcheck in JSON-Exec-Form und `.flake8` in der Lint-Stage kopiert.

Docker-Lint- und Runtime-Build sind erfolgreich. Ein Wegwerf-Container antwortet auf
`/selfservice/health` mit `{"status":"ok"}` und läuft als UID 2007. Produktive Systeme
wurden nicht verändert.

---

## 22. Nachtrag 2026-12-18: Tenant-Abgleich umgesetzt

Task 9.5 ist abgeschlossen. `tests/check-tenant-consistency.sh` liest die Selfservice-
Tenants inklusive Status und die im InfluxDB-Zeitfenster aktiven `tenant_id`-Werte,
vergleicht beide Richtungen und unterscheidet `SELF_ONLY`, `LEGACY_ALLOWED` und
`UNKNOWN_INFLUX_ONLY`. Bekannte Alt-IDs der flachen Struktur bleiben während des
Rollback-Fensters erlaubt; unbekannte Influx-Tenants lassen das Skript fehlschlagen.

Der Lauf auf mintfv mit einem 24-Stunden-Fenster ergab:

```text
SELF_ONLY|active|de-sh-privat-sebo
LEGACY_ALLOWED|de-hh-mintfv-uwbox02
LEGACY_ALLOWED|de-hh-mintfv-uwbox22
LEGACY_ALLOWED|de-hh-mintfv-uwbox23
ZUSAMMENFASSUNG|selfservice=2|influx=4|self_only=1|legacy_allowed=3|unknown=0
OK: Keine unbekannten InfluxDB-Tenants.
```

`bash -n` und `shellcheck -x` sind grün. Für den Produktionslauf wurde das Skript
temporär in den Checkout gelegt und danach wieder entfernt; produktive Konfiguration
und Daten wurden nicht verändert. OpenSpec-Fortschritt: **44/52 Tasks**.

---

## 23. Nachtrag 2026-12-18: Playwright-Suiten gegen lokalen Stack

Task 9.2 ist abgeschlossen. Ausgeführt wurden die drei Suiten bei HEAD `71ca9d8`
(Codebasis `8ddfbc8` plus abgeschlossener Task 9.5) in einem Wegwerf-Stack mit
`COMPOSE_PROJECT_NAME=mintfv`, `docker-compose.yaml` und einem temporären Overlay.
Das Overlay nutzte benannte Volumes für Mosquitto, InfluxDB, Grafana, Node-RED,
Selfservice und Certbot; die eingecheckten Konfigurationsdateien blieben unverändert.

| Suite | BaseURL | Ergebnis |
|---|---|---|
| `selfservice` | `http://selfservice:5000` | 8/8 bestanden |
| `grafana` | `http://grafana:3000/grafana` | 7/7 bestanden |
| `nginx` | `https://nginx:8443` | 20/20 bestanden |

Damit wurden **35 Tests in 3 Suiten** erfolgreich ausgeführt.

Die HTML-Reports wurden pro Suite separat gesichert:

- `/private/var/folders/54/wv03k4b956s_vlc3zlmg5_0w0000gn/T/opencode/playwright-reports/selfservice/index.html`
- `/private/var/folders/54/wv03k4b956s_vlc3zlmg5_0w0000gn/T/opencode/playwright-reports/grafana/index.html`
- `/private/var/folders/54/wv03k4b956s_vlc3zlmg5_0w0000gn/T/opencode/playwright-reports/nginx/index.html`

Lokale, nur im Wegwerf-Overlay gesetzte Anpassungen:

- `SESSION_COOKIE_SECURE=false` für die direkte HTTP-BaseURL; ohne diese Einstellung
  verwirft der Browser das Session-Cookie und der CSRF-Test schlägt mit HTTP 400 fehl.
- Höheres `nproc`-Limit für `decap-cms`.
- Node-RED-Healthcheck auf `/` statt `/nodered/`.
- `chmod 640` für das erzeugte Dummy-Private-Key im Certbot-Volume.
- Gültige Mosquitto-2-Dateien aus den `.example`-Vorlagen und ein Dummy-Influx-Token.

Der erste Selfservice-Lauf ohne `SESSION_COOKIE_SECURE=false` endete mit 7/8; der
anschließende Lauf mit der lokalen Override-Einstellung war vollständig grün. Die
bekannte Referer-Limitation bei `https://nginx:8443` trat hier nicht auf, weil die
Selfservice-Suite direkt gegen Port 5000 lief.

Produktive Systeme wurden durch diese Prüfung nicht verändert. OpenSpec-Fortschritt:
**45/52 Tasks**.

---

## 24. Nachtrag 2026-12-18: uwbox22 und uwbox23 migriert

Die Tasks 7.4 und 7.6 sind abgeschlossen.

**uwbox22** wurde ohne Geräteumkonfiguration in die neue Struktur eingebunden:
Selfservice-Tenant `de-hh-mintfv`, Gerät `uwbox22`, Account `de-hh-mintfv.uwbox22`
und eine Node-RED-Duplizierung alter Nachrichten mit den neuen Tags. Der Backfill
kopierte 129.207 Punkte bis `18:20 UTC`; der Zielbestand beträgt 129.208 Punkte.
Der Smoke-Test bestätigt `uwbox22 (neu)` und `SMOKE_OK`.

**uwbox23** wurde nach dem uwbox22-Aufbau migriert. Der Backfill umfasste 226.140
Punkte bis `18:28 UTC` plus 13 Punkte Delta bis zum Cutover `18:44:50 UTC`. Nach
einem InfluxDB-OOM wurde der Rest ab dem letzten erfolgreichen Fenster fortgesetzt.
Das Gerät wurde per MQTT-Backlog auf `de-hh-mintfv.uwbox23`, `Topic uwbox23` und
`FullTopic umweltbox/de-hh-mintfv/%topic%/%prefix%/` umgestellt. Es verband sich
um `18:45 UTC`, neue Punkte und das Dashboard-Symbol `uwbox23` sind nachgewiesen;
`SMOKE_OK` mit `uwbox23 (neu)`.

Die ACL des Smoke-Users wurde vom alten auf das neue uwbox23-Topic umgestellt.
Der temporäre Cutover-Account wurde entfernt. InfluxDB läuft weiterhin mit dem
temporären Override (10.000 Dateien, 6 GiB), bis uwbox02 migriert ist; danach ist
der Override zu entfernen und InfluxDB mit der Basis-Konfiguration neu zu erstellen.

OpenSpec-Fortschritt: **47/52 Tasks**. Offen bleiben uwbox02, der reale Rollback,
die Monatsbeobachtung, uwboxsebo nach Installation und Task 9.3.

---

## 25. Nachtrag 2026-12-19: uwbox22 dauerhaft am Gerät umgestellt

Die Geräteumkonfiguration von uwbox22 ist jetzt ebenfalls abgeschlossen; der
Nachtrag 24 ist damit überholt, soweit er „Gerät unverändert" beschreibt.

Die MQTT-Backlogs vom 18.12. und vom frühen 19.12. kamen nicht an, weil das Gerät
offline war und der Tasmota-Webserver danach keine Antworten lieferte. Ein
MQTT-Neustart machte die WebUI wieder erreichbar. Über
`http://uwbox22.local/cm` wurde ein Backlog gesetzt mit `Topic uwbox22`,
`FullTopic umweltbox/de-hh-mintfv/%topic%/%prefix%/`, `MqttClient uwbox22`,
`MqttUser de-hh-mintfv.uwbox22`, neuem MQTT-Passwort, `MqttTLS 1`,
`TelePeriod 300` und `SaveData`. Das Passwort wurde zuvor auf mintfv für den
Account `de-hh-mintfv.uwbox22` gesetzt.

Nach einem Geräteneustart sind alle Werte erhalten (Status 6: `MqttClient uwbox22`,
`MqttUser de-hh-mintfv.uwbox22`, `MqttCount 1`), die dauerhafte Speicherung ist
damit bewiesen. Das Gerät verbindet sich unter der neuen Identität; neue InfluxDB-
Punkte liegen unter `tenant_id=de-hh-mintfv`, `device_id=uwbox22`, alte Tags
erhalten keine neuen Punkte. uwbox23 bleibt unverändert korrekt.

`./tests/mqtt-acl-smoke.sh`: `SMOKE_OK` mit uwbox01, uwbox22 (neu) und uwbox23
(neu). `./tests/check-tenant-consistency.sh` ist mit `LEGACY_TENANTS=cmnd` grün;
zwei Testpunkte aus der Fehlersuche können in InfluxDB 3 Core nicht gelöscht
werden und sind in `13_Migration_und_Backfill.md` dokumentiert.

Der Node-RED-Duplikationspfad für uwbox22 ist jetzt inaktiv und wird in der
Beobachtungsphase entfernt. Der OpenSpec-Stand bleibt bei **47/52 Tasks**.

---

## 26. Nachtrag 2026-12-20: Grafana-Legenden ohne `value`

Im eingebetteten Dashboard „mintfv - Umweltbox Übersicht" zeigten die drei
Zeitreihen-Panels Legendeneinträge wie „value uwbox22". Ursache war die
SQL-Spalte `value`, die Grafana als Teil des Seriennamens verwendet hat.

Betroffen waren sechs Dateien unter `grafana/dashboards/`. Die Messspalte ist
jetzt je Panel als `value AS "°C"` beziehungsweise `value AS "%"` aliast; bei
Panels mit gemischten Sensorarten wurde das im Repo bereits bewährte Muster
`value AS " "` übernommen. Titel, UID, Filter, Messwerte und Tenant-Auswahl
blieben unverändert.

Prüfergebnis: alle acht Dashboard-Dateien sind JSON-gültig, eine Suche findet
keine Zeitreihen-Abfrage mehr mit nacktem `value`. Der Alias `value AS "°C"`
wurde gegen die produktive InfluxDB 3 ausgeführt und liefert dieselben
Messpunkte. Sichtprüfung im iframe und Playwright-Suite `grafana` stehen noch
aus.

OpenSpec: neuer Change `grafana-dashboard-beschreibung-value` mit 10 Tasks.

---

*Erstellt: 2026-11-19. Nachfolgende Änderungen an Doku/Code bitte hier gegenlesen.*
