# Proposal

## Why

`./mintfv.sh stop` und `./mintfv.sh start` sind nach den letzten Änderungen nicht mehr verlässlich: Beim Start bleiben Dienste im Status `Created` oder `starting`, obwohl das Skript Erfolg meldet. Ein reproduzierter Zyklus mit `docker compose stop`/`start` brach mit `nginx: [emerg] host not found in upstream "selfservice"` ab und ließ `certbot` und `mcp-grafana` ungestartet. Ursache ist die fehlende Start-Abhängigkeit von nginx zu seinen Upstreams sowie eine feste Wartezeit von zehn Sekunden ohne Statusprüfung.

## What Changes

- `docker-compose.yaml`: `nginx.depends_on` um die proxied Dienste `selfservice`, `grafana`, `nodered`, `influxdb` und `decap-cms` ergänzen (`service_started`), damit nginx nie vor einem Upstream ohne Netzwerk-Adresse startet.
- **BREAKING** `mintfv.sh stop` nutzt `docker compose stop` statt `docker compose down`; Container und Netzwerk bleiben erhalten, statt entfernt zu werden.
- `mintfv.sh start` nutzt `docker compose start` und wartet begrenzt auf `running`/`healthy` statt pauschal zehn Sekunden zu schlafen; bei Fehlern SHALL das Skript Status und Logs ausgeben und nicht mit Erfolg enden.
- Neuer Befehl `mintfv.sh recreate` für `docker compose up -d`, damit Compose-Änderungen und neue Images weiterhin übernommen werden; danach SHALL nginx per `HUP` neu laden.
- `mintfv.sh restart` SHALL dieselbe Health-Prüfung wie `start` verwenden.
- Dokumentation der Betriebsbefehle in `README.md`/`AGENTS.md` anpassen.

## Capabilities

### New Capabilities

- `stack-lifecycle`: Verhalten der Compose-Stack-Befehle `stop`, `start`, `restart` und `recreate` inklusive Health-Warten, Fehlerbehandlung und nginx-Reload.

### Modified Capabilities

- Keine.

## Impact

- `mintfv.sh`, `docker-compose.yaml`, `README.md`, `AGENTS.md`.
- Produktivsystem `mintfv.peddy.net`: Container werden beim Stop nicht mehr entfernt; `recreate` bleibt der Weg für Deployments.
- Verifikation: `bash -n`, `shellcheck`, lokaler Compose-Stop/Start-Zyklus und `tests/mqtt-acl-smoke.sh` auf dem Produktivsystem.
