# Tasks

## 1. Compose-Abhängigkeiten

- [x] 1.1 In `docker-compose.yaml` `nginx.depends_on` um `selfservice`, `grafana`, `nodered`, `influxdb` und `decap-cms` mit `condition: service_started` ergänzen; Verifikation: `docker compose config --quiet` und `docker compose up -d --dry-run` zeigen nginx erst nach diesen Diensten.
- [x] 1.2 Die neuen Abhängigkeiten in `nginx/README.md` kurz dokumentieren; Verifikation: Abschnitt „Kompletter Neustart“ nennt die Upstream-Abhängigkeiten und den Grund (`host not found in upstream`).

## 2. Skript-Verhalten

- [x] 2.1 In `mintfv.sh` eine `wait_for_healthy()`-Funktion mit konfigurierbarem Timeout (Standard 180 s) ergänzen: Dienste ohne Healthcheck zählen als bereit, `certbot-init` mit Exit-Code 0 zählt als bereit; Verifikation: `bash -n mintfv.sh` und `shellcheck mintfv.sh` ohne Fehler.
- [x] 2.2 `stop`/`start` auf `docker compose stop`/`start` und `restart` auf `stop` + `start` umstellen; Verifikation: `./mintfv.sh stop` zeigt `Exited`-Container ohne Entfernung, `./mintfv.sh start` kehrt erst nach `running|healthy` aller Dienste zurück.
- [x] 2.3 Bei Timeout oder fehlgeschlagenem Dienst Status und letzte Logs ausgeben und mit Fehler beenden; Verifikation: simulierte fehlgeschlagene Prüfung endet mit Exit-Code ungleich 0 und enthält den Dienstnamen.
- [x] 2.4 Neuen Befehl `recreate` mit `docker compose up -d` und anschließendem `docker compose kill -s HUP nginx` ergänzen sowie in `show_usage` aufnehmen; Verifikation: `./mintfv.sh` zeigt `recreate`, ein lokaler Lauf startet alle Container und nginx bleibt healthy.

## 3. Dokumentation

- [x] 3.1 `README.md` und `AGENTS.md` um `recreate` ergänzen und die neue Bedeutung von `stop`/`start` beschreiben; Verifikation: aufgelistete Befehle entsprechen `show_usage` und `stop` wird nicht mehr als `docker compose down` beschrieben.

## 4. Verifikation

- [x] 4.1 Lokalen Zyklus `recreate` → `stop` → `start` → `status` ausführen; Verifikation: `docker compose ps -a` zeigt keine Dienste in `Created` oder `health: starting`, nginx-Logs enthalten kein `host not found in upstream`.
- [ ] 4.2 Produktiv-Deploy: geänderten Stand auf `mintfv` auschecken, `./mintfv.sh recreate` und einen `stop`/`start`-Zyklus ausführen; Verifikation: alle Dienste up/healthy, `/selfservice/health` liefert 200.
- [ ] 4.3 `./tests/mqtt-acl-smoke.sh` auf `mintfv` ausführen; Verifikation: Ausgabe enthält `SMOKE_OK`, ACL und Passwortdatei bleiben unverändert.
- [ ] 4.4 Abschließend `bash -n mintfv.sh`, `shellcheck mintfv.sh`, `docker compose config --quiet` und `git status --porcelain` prüfen; Verifikation: keine Fehler, keine unerwarteten Änderungen.

## Workflow follow-up

- Nach Abnahme den Change verifizieren und archivieren; die Delta-Spec wird dabei nach `openspec/specs/stack-lifecycle/spec.md` synchronisiert.
