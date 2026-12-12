# Proposal

## Why

Grafana, Node-RED, `validate.sh` und die Setup-/CLI-Skripte nutzen heute denselben InfluxDB-Admin-Token (`*:*:*`) aus `influxdb/tokens/admin.token` bzw. `.env`. Ein kompromittierter Verbraucher erhält damit vollen Datenbankzugriff, und eine Rotation erfordert einen synchronen Wechsel aller Verbraucher. InfluxDB 3 Core 3.8.0 unterstützt keine ressourcenbegrenzten Tokens (`influxdb3 create token` kennt nur `--admin`); echtes Least Privilege ist ohne Enterprise-Lizenz nicht erreichbar. Umso wichtiger sind getrennte, einzeln rotierbare Tokens sowie eine ehrliche Dokumentation dieser Grenze.

## What Changes

- Drei zweckgebundene, benannte Admin-Tokens: `mintfv-grafana`, `mintfv-nodered` und `mintfv-setup`. Der bestehende Operator-Token in `influxdb/tokens/admin.token` bleibt nur für Initialisierung, CLI und Token-Verwaltung reserviert.
- **BREAKING** für lokale Deployments: `.env` erhält die neuen Schlüssel `INFLUXDB_GRAFANA_TOKEN` und `INFLUXDB_NODERED_TOKEN`. Der alte Schlüssel `INFLUXDB_TOKEN` wird nur noch für Setup/CLI verwendet.
- Grafana-Provisioning (`grafana/provisioning/datasources/influxdb.yaml`) und Node-RED-Flows beziehen ihren Token aus den jeweiligen neuen Variablen; `docker-compose.yaml` reicht sie gezielt an die Dienste weiter.
- `validate.sh` liest keinen Token mehr aus `influxdb/tokens/admin.token`; es prüft den auth-freien internen Endpoint `http://localhost:8181/health` per `docker compose exec influxdb` und benötigt dafür kein Token. Der nginx-Pfad `/influxdb/health` ist dagegen nicht auth-frei und bleibt außen vor.
- Eine dokumentierte Rotationsprozedur (`influxdb/README.md`): neuen benannten Token erzeugen, `.env` aktualisieren, betroffene Dienste neu erzeugen, Funktionsprüfung, den alten *benannten* Token per `influxdb3 delete token --token-name …` widerrufen. Der Operator-Token `_admin` bleibt davon unberührt. Token-Werte werden weder geloggt noch in Commits geschrieben.
- Die Dokumentation (`AGENTS.md`, `env.example`, Service-READMEs, Abgleich-Dokument Nachtrag 18) benennt explizit, dass die Tokens weiterhin Admin-Rechte haben und die Trennung nur Tokens/Rotation, nicht Rechtebegrenzung bedeutet.

## Capabilities

### New Capabilities

- `influxdb-token-management`: Zweckgebundene InfluxDB-Tokens, ihre Verteilung an Grafana und Node-RED, getrennte Rotation und Widerruf sowie der Umgang mit der Core-Limitation (nur Admin-Tokens).

### Modified Capabilities

- Keine. Die fachlichen Anforderungen an Dashboards, Smoketest-Ergebnisse und CI ändern sich nicht; betroffen sind ausschließlich Zugangsdaten und ihre Verwaltung.

## Impact

- `docker-compose.yaml`, `grafana/provisioning/datasources/influxdb.yaml`, `nodered/data/flows.json`
- `validate.sh`, `setup_influxdb.sh`, `test_mqtt_pipeline.sh`, `setup_nodered_mqtt_user.sh`
- `.env` / `env.example`, `influxdb/tokens/` (nur lokale, gitignorierte Tokendatei)
- `influxdb/README.md`, `grafana/README.md`, `nodered/README.md`, `AGENTS.md`, `docs/Projekt-Meta-Doku/10_Doku_Code_Abgleich_2026-11.md`
- Keine Änderung an InfluxDB-Version, Netzwerkfreigaben oder GitHub-Secrets; kein Token-Wert wird Teil des Repos.
