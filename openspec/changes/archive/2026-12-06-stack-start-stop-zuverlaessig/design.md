# Design

## Context

Der Stack wird über `mintfv.sh` und `docker-compose.yaml` betrieben. `start` ist derzeit `docker compose up -d` plus ein fester `sleep 10`, `stop` ist `docker compose down`; `restart` nutzt `docker compose restart` ohne Statusprüfung. nginx löst die Upstream-Hostnamen in `nginx/conf.d/02-ssl.conf` beim Start statisch auf. Experimente auf `mintfv` haben gezeigt: Nach `docker compose stop` haben die Container keine Netzwerk-IP mehr; ein anschließendes `docker compose start` startet nginx vor `selfservice` und bricht mit `nginx: [emerg] host not found in upstream "selfservice"` ab. Die bestehenden `depends_on`-Einträge von nginx decken nur `certbot-init` und `mosquitto` ab; `grafana`, `nodered` und `influxdb` sind auskommentiert, `selfservice` und `decap-cms` fehlen. Siehe proposal.md für die Motivation.

## Goals / Non-Goals

**Goals:**

- `stop`/`start` als schneller, zerstörungsfreier Zyklus: Container und Netz bleiben erhalten.
- Ein `start` darf nur bei tatsächlich betriebsbereiten Diensten erfolgreich sein.
- nginx darf nie wegen eines noch nicht gestarteten Upstreams scheitern.
- Konfigurations- und Image-Änderungen bleiben über einen expliziten `recreate`-Befehl möglich.

**Non-Goals:**

- Änderung von Healthcheck-Definitionen, Security-Optionen, Volumes oder Berechtigungen.
- Umbau der nginx-Konfiguration auf dynamische Resolver-Variablen.
- Automatisches Deployment oder `git pull` durch das Skript.

## Decisions

**1. nginx-Abhängigkeiten in `docker-compose.yaml` ergänzen.**

`nginx.depends_on` erhält `selfservice`, `grafana`, `nodered`, `influxdb` und `decap-cms` mit `condition: service_started`. `service_started` genügt, weil Docker beim Start die Netzwerk-Adresse zuweist; `service_healthy` würde den Start unnötig verzögern. Alternative: Upstreams in der nginx-Konfiguration als Variablen mit `resolver 127.0.0.11` zu definieren. verworfen, weil dazu alle `proxy_pass`-Zeilen geändert werden müssten und der IP-Cache nach `recreate` weiterhin ein `HUP` bräuchte.

**2. `stop`/`start` auf `docker compose stop`/`start` umstellen.**

Ein Stop entfernt keine Container; ein Start muss nicht alle Abhängigkeiten neu aufbauen. Alternative: bisheriges `down`/`up` behalten und nur die Wartezeit ergänzen. verworfen, weil der komplette Recreate langsam ist, alle IPs ändert und die Kaskade `Created`-Zustände erzeugt, die der Nutzer beobachtet hat.

**3. Neuer Befehl `recreate` statt `start` mit `up -d` zu überladen.**

`recreate` führt `docker compose up -d` aus und sendet danach `docker compose kill -s HUP nginx`. Damit bleiben Deployments möglich, ohne den schnellen `start`-Pfad mit Recreate-Semantik zu vermischen. `restart` wird auf `stop` + `start` umgestellt und nutzt damit dieselbe Prüfung.

**4. Eigene Health-Wartefunktion statt `docker compose up --wait`.**

Die Wartefunktion prüft `docker compose ps --format json` zyklisch bis zu einem konfigurierbaren Timeout (Standard 180 Sekunden). Ein Dienst gilt als bereit, wenn er läuft und entweder keinen Healthcheck hat oder `healthy` ist; `certbot-init` gilt bei `Exited (0)` als bereit. Bei Ablauf gibt das Skript Status und letzte Logs aus und endet mit Fehler. Alternative: `docker compose up -d --wait --wait-timeout`. verworfen, weil die Bedeutung für einmalig ausgeführte Container wie `certbot-init` nicht über alle Compose-Versionen hinweg eindeutig ist und `start` separat geprüft werden muss.

## Risks / Trade-offs

- [Zusätzliche Abhängigkeiten verzögern den nginx-Start] → nur `service_started`, nicht `service_healthy`; Verzögerung bleibt im Sekundenbereich.
- [InfluxDB braucht bei wachsender Snapshot-Zahl länger] → Timeout konfigurierbar (Standard 180 s); bei Ablauf werden Logs ausgegeben statt fälschlich Erfolg zu melden.
- [`stop` lässt `Exited`-Container zurück] → bewusst; `recreate` und `cleanup` bleiben die Wege für Entfernung bzw. Neuaufbau.
- [`recreate` ändert IPs] → nginx-HUP direkt im Befehl; ohne HUP können Upstream-Caches veralten.
- [`certbot-init` läuft bei `recreate` erneut] → erkennt vorhandenes Zertifikat, Exit 0, keine Zertifikatsänderung.

## Migration Plan

1. Änderungen an `docker-compose.yaml` und `mintfv.sh` committen.
2. Auf `mintfv` den neuen Stand auschecken und `./mintfv.sh recreate` ausführen, damit die geänderten Abhängigkeiten wirksam werden.
3. Mindestens einen Zyklus `./mintfv.sh stop` + `./mintfv.sh start` durchführen und `docker compose ps -a` sowie die Route `/selfservice/health` prüfen.
4. `./tests/mqtt-acl-smoke.sh` ausführen; Ergebnis muss `SMOKE_OK` sein.
5. Rollback: vorherigen Commit auschecken und erneut `recreate`; Container und Datenbank bleiben dabei unangetastet.
