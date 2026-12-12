# Design

## Context

Siehe `proposal.md` für die Motivation. Ist-Stand (verifiziert gegen `docker-compose.yaml`, Grafana-Provisioning, `nodered/data/flows.json`, `validate.sh` und den laufenden Stack auf mintfv):

- InfluxDB 3 Core 3.8.0; `influxdb3 create token --help-all` bietet nur `--admin` mit `--name` und `--expiry`. Es gibt keine `--permission`-Option, keine Resource-Tokens und keinen Enterprise-Endpunkt. `influxdb3 delete token --token-name <name>` und `influxdb3 show tokens` stehen zur Verfügung.
- Der Operator-Token liegt in `influxdb/tokens/admin.token` (JSON, `.token`-Feld, gitignoriert, `ro` in den Container gemountet). In `.env` existiert `INFLUXDB_TOKEN` und wird per Compose an Grafana und Node-RED gereicht.
- Grafana nutzt `${INFLUXDB_TOKEN}` in `grafana/provisioning/datasources/influxdb.yaml`; Node-RED nutzt `env.get("INFLUXDB_TOKEN")` in zwei Function-Nodes.
- `validate.sh` liest den Admin-Token aus der Datei und sendet ihn an `/influxdb/health`, obwohl der Server mit `--disable-authz=health,ping` läuft.
- `test_mqtt_pipeline.sh` und `setup_nodered_mqtt_user.sh` geben in Hinweistexten den Token-Wert mit `echo` aus.
- Kein Token-Wert liegt im Repository; `.env` und `influxdb/tokens/` sind gitignoriert.

## Goals / Non-Goals

**Goals:**

- Pro Verbraucher ein eigener, benannter Token mit eigener Rotation und eigenem Widerruf.
- Der Operator-Token verlässt die Token-Verwaltung nicht.
- Healthprüfung und Hilfsskripte kommen ohne Admin-Token in Logs aus.
- Die fehlende Rechtebegrenzung durch Core ist in Doku und Artefakten explizit benannt.

**Non-Goals:**

- Keine echte Read-Only-/Write-Only-Berechtigung: Core bietet sie nicht. Ein Wechsel auf Enterprise/Cloud ist nicht Teil dieses Changes.
- Kein nginx-basierter Endpoint-Schutz, keine neuen Proxy-Regeln und keine Änderung an Netzwerkfreigaben.
- Keine Änderung an InfluxDB-Version, Datenbanken, Measurement-Schema oder GitHub-Secrets.
- Keine Rotation bestehender MQTT- oder SMTP-Zugangsdaten.

## Decisions

**1. Drei benannte Admin-Tokens statt eines gemeinsamen Tokens.** `mintfv-grafana`, `mintfv-nodered` und `mintfv-setup` werden mit `influxdb3 create token --admin --name …` aus dem Operator-Token erzeugt. `mintfv-setup` ersetzt den bisherigen Wert von `INFLUXDB_TOKEN` in den CLI-Hilfsskripten; der Operator-Token bleibt nur für Erzeugung, Rotation und Widerruf. Namenskonvention und Zweck stehen in `influxdb/README.md`. Alternative: nur zwei Tokens und Operator-Token für CLI – verworfen, damit der Operator-Token nie in `.env` oder Skripten auftaucht.

**2. Neue `.env`-Variablen, keine Wizard-Logik.** `INFLUXDB_GRAFANA_TOKEN` und `INFLUXDB_NODERED_TOKEN` werden in `env.example` als Platzhalter dokumentiert und in `docker-compose.yaml` gezielt an die jeweiligen Dienste gereicht. `INFLUXDB_TOKEN` bleibt für CLI-Skripte. Alternative: beide Dienste über eine gemeinsame Variable mit nachgelagertem Mapping – verworfen, weil Rotation dann nicht unabhängig möglich wäre.

**3. Token-Erzeugung ohne Echo, mit direktem Schreiben in `.env`.** Ein shellbasierter Abschnitt in `influxdb/README.md` beschreibt die Erzeugung so, dass der Token nur in eine Shell-Variable und anschließend in `.env` geschrieben wird (`chmod 600` bleibt erhalten). Dabei ist zwingend `--format json | jq -r '.token'` zu verwenden: `--format text` liefert farbigen Menschenlesetext, der kein gültiger Token ist. Das Löschen erfordert eine `yes`-Bestätigung. `--expiry` wird optional dokumentiert; ein Ablauf darf nicht unbemerkt bleiben, deshalb ist die Ablaufprüfung Teil der Rotation. Alternative: Tokens in `influxdb/tokens/*.token` ablegen – verworfen, weil die Dienste sie ohnehin aus `.env` beziehen und eine zweite Kopie die Rotation erschwert.

**4. `validate.sh` ohne InfluxDB-Autorisierung.** Der Server schaltet nur `/health` und `/ping` auth-frei (`--disable-authz=health,ping`), nicht den nginx-Pfad `/influxdb/health` – dort liefert ein anonymer Aufruf 401. Das Skript ruft daher `localhost:8181/health` per `docker compose exec influxdb` auf, sendet keinen `Authorization`-Header und liest keine Tokendatei. Alternativen: `mintfv-setup`-Token aus `.env` (verworfen: unnötige Admin-Credentials im Skript) oder nginx-Rewrite auf `/health` (verworfen: zusätzliche Proxy-Regel ohne Gewinn für die Validierung).

**5. Hinweistexte ohne Token-Werte.** Die `echo`-Ausgaben in `test_mqtt_pipeline.sh` und `setup_nodered_mqtt_user.sh` zeigen künftig nur noch den Variablennamen (z. B. `--token '$INFLUXDB_TOKEN'` als literalem Hinweis) statt des aufgelösten Werts. Alternative: komplette Ausgabe entfernen – verworfen, weil die Befehle als Kopierhilfe nützlich sind.

**6. Dokumentation statt illusorischer Sicherheit.** `influxdb/README.md`, `grafana/README.md`, `nodered/README.md`, `AGENTS.md` und Nachtrag 18 erhalten denselben Hinweis: die Tokens sind zweckgebunden und rotierbar, aber alle Admin-Tokens mit vollen Rechten; Core erzwingt keine Read-/Write-Scopes.

## Risks / Trade-offs

- [Weiterhin volle Rechte pro Token] → Mitigation: getrennte Rotation und Widerruf, Dokumentation der Grenze, kein Token in Logs; für echte Scopes Enterprise-Entscheidung mit dem Benutzer treffen.
- [Falsch gesetzte `.env` nach Rotation] → Mitigation: Funktionsprüfung für Grafana- und Node-RED-Pfad direkt nach dem Recreate, alter Token erst danach löschen.
- [Ablaufdatum bei `--expiry`] → Mitigation: Standard ohne Ablauf; bei Ablauf-Option Datum in der Doku und Warnung im Rotationsschritt.
- [Compose-Updates ohne Recreate] → Mitigation: `docker compose up -d --force-recreate grafana nodered` gemäß AGENTS.md; danach nginx-HUP bei 502.
- [Token-Leak in Logs trotz Änderung] → Mitigation: `git grep` auf Variablen und Token-Werte, Skripte mit `bash -n` und `shellcheck` prüfen.

## Migration Plan

1. Auf mintfv mit dem Operator-Token drei benannte Tokens erzeugen, Werte ausschließlich in `.env` schreiben; bestehenden `INFLUXDB_TOKEN`-Wert durch `mintfv-setup` ersetzen.
2. Geänderte Dateien lokal/committen, vom Benutzer pushen lassen, auf mintfv `git pull` ausführen.
3. `docker compose up -d --force-recreate grafana nodered` (sowie nginx-HUP falls nötig), danach Health, Grafana-Datasource-Query und Node-RED-Schreibpfad prüfen.
4. `validate.sh` ausführen; `./tests/mqtt-acl-smoke.sh` muss `SMOKE_OK` ausgeben.
5. Verwaiste benannte Tokens erst nach erfolgreicher Prüfung per `influxdb3 delete token --token-name …` widerrufen; der Operator-Token `_admin` bleibt erhalten, weil er weiterhin für Verwaltung und Rotation gebraucht wird. `influxdb3 show tokens` enthält `_admin` plus die drei neuen Namen.
6. Rollback: `.env` auf die vorherigen Werte zurücksetzen, Dienste erneut recreate, gelöschten Token ggf. neu erzeugen. Ein Widerruf des Operator-Tokens ist auf Core nicht rückgängig zu machen – deshalb vorher nie löschen.

## Open Questions

Keine. Die Core-Limitation wurde mit dem Benutzer geklärt; die gewählte Variante (getrennte, rotierbare Admin-Tokens) ist festgelegt.
