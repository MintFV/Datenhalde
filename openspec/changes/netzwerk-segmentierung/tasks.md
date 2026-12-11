# Tasks

## 1. Vorbereitung

- [x] 1.1 Auf mintfv `docker network ls` und die belegten Subnetze prüfen, damit `172.21.0.0/24` bis `172.25.0.0/24` frei sind (Verifikation: keine Kollision in der Ausgabe).
- [x] 1.2 Ziel-`RELAY_FROM_HOSTS` (Mail-Subnetz `172.23.0.0/24` plus `127.0.0.1`/`::1`) festlegen und gegen die aktuelle Compose-Umgebung prüfen (Verifikation: `docker compose config` zeigt den Wert).

## 2. Compose-Segmentierung

- [x] 2.1 Netze `data`, `mqtt`, `mail`, `mcp` (jeweils `internal: true`, feste Subnetze) und `egress` in `docker-compose.yaml` definieren (Verifikation: `docker compose config -q`).
- [x] 2.2 Alle Dienste gemäß Netzmatrix zuordnen (`mintfv-network`: nginx, selfservice, grafana, nodered, decap-cms; `data`: nginx, grafana, nodered, influxdb; `mqtt`: nginx, nodered, mosquitto; `mail`: grafana, selfservice, smtp-relay; `mcp`: grafana, mcp-grafana; `egress`: certbot, smtp-relay) (Verifikation: `docker compose config` enthält je Dienst nur die vorgesehenen Netze).
- [x] 2.3 `certbot-init` und `mosquitto-reload` auf `network_mode: none` setzen (`mosquitto-admin` hat es bereits) (Verifikation: `docker compose config` zeigt `network_mode: none`).
- [x] 2.4 `RELAY_FROM_HOSTS` des SMTP-Relays auf das Mail-Subnetz anpassen (Verifikation: Wert in `docker compose config`).

## 3. Testwerkzeuge

- [x] 3.1 `tests/run-tests.sh`: für die InfluxDB-Suite das Data-Netz verwenden (Auto-Erkennung, überschreibbar per `MINTFV_TEST_NETWORK`) (Verifikation: Aufruf mit Docker-Stub zeigt das erwartete `--network`).
- [x] 3.2 Den Playwright-Aufruf weiter über `sh -c` ausführen und `shellcheck tests/run-tests.sh` sauber halten (Verifikation: `shellcheck` ohne Befund).

## 4. Test auf mintfv

- [x] 4.1 Änderungen auf mintfv einspielen und betroffene Dienste per `docker compose up -d --force-recreate` neu erzeugen (Verifikation: alle Dienste `Up`/`healthy`).
- [x] 4.2 Endpunkt-Checks durchführen: `/`, `/selfservice/health`, `/grafana/api/health`, `/nodered/`, `/auth` (Verifikation: gleiche Statuscodes wie vor der Änderung, kein 502).
- [x] 4.3 MQTT-TLS prüfen und `./tests/mqtt-acl-smoke.sh` ausführen (Verifikation: Ausgabe `SMOKE_OK`).
- [x] 4.4 Testmail senden und Empfang prüfen (Verifikation: `./mintfv.sh test-email hugo@peddy.net`, Mail per himalaya im Postfach, Header `CV=yes`).
- [x] 4.5 Negativtests durchführen: aus `selfservice` ist `influxdb:8181` nicht erreichbar, aus `mcp-grafana` ist `mosquitto:1883` nicht erreichbar (Verifikation: Verbindung schlägt fehl).
- [x] 4.6 Playwright-Suites ausführen, mindestens `influxdb`, `selfservice` und `nginx` (Verifikation: InfluxDB 5/5 und nginx 19/19 grün; Selfservice 6/7 – der Test „invalid login" scheitert an Flask-WTFs strikter Referer-Prüfung, weil im Test `https://nginx:8443` als Host, aber der Referer mit Port gesendet wird. Bewusst als Test-Limitation akzeptiert, keine Änderung an `proxy_set_header Host`, damit kein vorgeschalteter Host-Header die Prüfung beeinflussen kann).
- [x] 4.7 Volltest `./mintfv.sh stop` und `./mintfv.sh start` (Verifikation: alle Dienste healthy, Endpunkt-Checks erneut erfolgreich).

## 5. Doku und Abschluss

- [x] 5.1 `docs/Projekt-Meta-Doku/02_Architektur_Uebersicht.md` vom Vorschlag auf den umgesetzten Ist-Stand ziehen (Verifikation: Tabelle entspricht `docker compose config`).
- [x] 5.2 `docs/Projekt-Meta-Doku/10_Doku_Code_Abgleich_2026-11.md` um das Ergebnis als Nachtrag ergänzen (Verifikation: Datum, Maßnahme und Verifikation dokumentiert).
- [x] 5.3 `openspec validate netzwerk-segmentierung --strict` ausführen (Verifikation: keine Fehler).

## Workflow follow-up

- Nach erfolgreicher Abnahme und Review: Change archivieren (`openspec archive netzwerk-segmentierung`), dabei wird die Delta-Spec in `openspec/specs/network-segmentation/spec.md` übernommen.
