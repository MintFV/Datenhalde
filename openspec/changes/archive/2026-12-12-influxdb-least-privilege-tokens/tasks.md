# Tasks

## 1. Tokens auf mintfv anlegen

- [x] 1.1 Mit dem Operator-Token aus `influxdb/tokens/admin.token` die drei benannten Tokens `mintfv-grafana`, `mintfv-nodered` und `mintfv-setup` erzeugen (`influxdb3 create token --admin --name …`); Werte ausschließlich in einer Shell-Variable und danach in `.env` schreiben, nie ausgeben; Verifikation: `influxdb3 show tokens --format json` auf mintfv zeigt genau diese drei Namen, keine Token-Werte im Output.
- [x] 1.2 `.env` auf mintfv um `INFLUXDB_GRAFANA_TOKEN` und `INFLUXDB_NODERED_TOKEN` ergänzen und `INFLUXDB_TOKEN` auf den Wert von `mintfv-setup` setzen; Verifikation: `grep -o '^[A-Za-z_][A-Za-z0-9_]*=' .env | sort` zeigt alle vier InfluxDB-Keys, ohne Werte; Dateirechte bleiben `600`.

## 2. Repo-Änderungen

- [x] 2.1 `env.example` um `INFLUXDB_GRAFANA_TOKEN` und `INFLUXDB_NODERED_TOKEN` mit Platzhaltern sowie den Hinweis ergänzen, dass alle Tokens Admin-Rechte haben und `INFLUXDB_TOKEN` nur für CLI/Setup dient; Verifikation: `git diff --check` ist sauber und die Datei enthält keine echten Token-Werte.
- [x] 2.2 `docker-compose.yaml` so anpassen, dass Grafana nur `INFLUXDB_GRAFANA_TOKEN` und Node-RED nur `INFLUXDB_NODERED_TOKEN` erhält; `INFLUXDB_TOKEN` wird aus diesen beiden Service-Blöcken entfernt; Verifikation: `docker compose config` parsiert ohne Fehler und ein gezielter `grep` auf die Service-Blöcke zeigt keine `INFLUXDB_TOKEN`-Zeile mehr.
- [x] 2.3 Grafana-Provisioning auf `${INFLUXDB_GRAFANA_TOKEN}` umstellen; Verifikation: YAML-Parser akzeptiert `grafana/provisioning/datasources/influxdb.yaml` und `grep` zeigt genau diesen Variablennamen.
- [x] 2.4 Beide Function-Nodes in `nodered/data/flows.json` auf `env.get("INFLUXDB_NODERED_TOKEN")` umstellen; Verifikation: `python3 -m json.tool nodered/data/flows.json` ist sauber und `grep` findet keinen `INFLUXDB_TOKEN`-Bezug mehr in der Datei.
- [x] 2.5 `validate.sh` ohne Tokendateizugriff und ohne `Authorization`-Header umbauen; der Healthcheck läuft über `docker compose exec influxdb curl -fsS http://localhost:8181/health` (der nginx-Pfad `/influxdb/health` ist nicht auth-frei); Verifikation: `bash -n validate.sh` und `shellcheck validate.sh` sind sauber, `grep` zeigt weder `admin.token` noch `Authorization` im InfluxDB-Abschnitt.
- [x] 2.6 Die `echo`-Hinweise in `test_mqtt_pipeline.sh` und `setup_nodered_mqtt_user.sh` so ändern, dass nur der Variablenname, nie der aufgelöste Token erscheint; Verifikation: `bash -n` und `shellcheck` für beide Skripte sind sauber und `grep -n '\$INFLUXDB_TOKEN'` zeigt nur literale Hinweise.
- [x] 2.7 Dokumentation aktualisieren: `influxdb/README.md` mit Erzeugungs-/Rotations-/Widerrufsprozedur und Core-Grenze, `grafana/README.md` und `nodered/README.md` auf die neuen Variablen, `AGENTS.md` sowie Nachtrag 18 auf den neuen Ist-Stand; Verifikation: alle genannten Dateien enthalten denselben Hinweis zur fehlenden Scope-Unterstützung und keine Token-Werte.

## 3. Deployment und Prüfung auf mintfv

- [x] 3.1 Nach `git pull` Grafana und Node-RED mit `docker compose up -d --force-recreate grafana nodered` neu erzeugen und bei 502 einen nginx-HUP ausführen; Verifikation: `docker compose ps` zeigt beide Dienste healthy und `/grafana/api/health` sowie `/nodered/` antworten erfolgreich.
- [x] 3.2 Funktionsprüfung der getrennten Tokens: Grafana-Datasource führt eine SQL-Abfrage auf `mintfv.sensors` aus und ein Node-RED-Schreibrequest erzeugt einen neuen Punkt; Verifikation: beide Pfade liefern Daten, und die Containerumgebungen zeigen nur die jeweilige neue Variable.
- [x] 3.3 `./validate.sh` und `./tests/mqtt-acl-smoke.sh` ausführen; Verifikation: der InfluxDB-Healthcheck ist erfolgreich, der Smoketest gibt `SMOKE_OK` aus und keine Ausgabe enthält einen Token-Wert.
- [x] 3.4 Verwaiste benannte Tokens per `influxdb3 delete token --token-name …` widerrufen; der Operator-Token `_admin` bleibt ausdrücklich erhalten, da er weiterhin für Erzeugung, Rotation und Widerruf benötigt wird; Verifikation: `influxdb3 show tokens` listet `_admin` plus genau die drei neuen Namen, und ein Abfrageversuch mit dem Operator-Token bleibt erfolgreich.

## 4. Abschluss

- [x] 4.1 `openspec validate influxdb-least-privilege-tokens --strict`, `git diff --check` und ein `git grep` auf Token-Werte ausführen; Verifikation: alles ist sauber, keine Geheimnisse im Working Tree, Commit mit einzeiliger Zusammenfassung anlegen (Push erfolgt durch den Benutzer).

## Workflow follow-up

- Nach Freigabe des Plans: Review durch den Benutzer, dann Apply, Tests auf mintfv, Verify und Archive gemäß OpenSpec-Workflow.
