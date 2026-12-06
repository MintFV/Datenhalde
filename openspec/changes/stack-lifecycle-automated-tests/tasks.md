# Tasks

## 1. Env-Override und Test-Fixture

- [x] 1.1 In `mintfv.sh` `MINTFV_ENV_FILE` mit Default `.env` ergänzen und in `check_requirements`/`load_config` verwenden; Verifikation: `bash -n` und `shellcheck` grün, ein Lauf mit `MINTFV_ENV_FILE=tests/.testenv` meldet die Testdomain statt der produktiven.
- [x] 1.2 `tests/.testenv` mit ausschließlich Dummy-Werten (inkl. `HEALTH_WAIT_TIMEOUT=5`) anlegen; Verifikation: `git check-ignore -v tests/.testenv` zeigt keine Ignore-Regel, und die Datei enthält keine echten Credentials.

## 2. Automatisiertes Testskript

- [x] 2.1 `tests/stack-lifecycle-test.sh` mit `set -euo pipefail`, `mktemp -d`, `trap`-Cleanup und einem Mini-Compose-Projekt (Upstream, `certbot-init`, nginx mit `depends_on`) erstellen; Verifikation: lokaler Lauf führt `recreate`, `stop`, `start` und `status` aus und endet mit Exit 0.
- [x] 2.2 Statische Prüfung der echten `docker-compose.yaml` per `docker compose config --format json` und `python3` ergänzen; Verifikation: das Skript schlägt fehl, wenn eine der fünf nginx-Abhängigkeiten in einer Testkopie entfernt wird.
- [x] 2.3 `fail()`-Helper ergänzen, der das geprüfte Szenario benennt und mit Exit 1 beendet; Verifikation: simuliert nicht betriebsbereiter Dienst führt zu Exit-Code ungleich 0 und zu einer Meldung mit Szenarioname.
- [x] 2.4 Hostunabhängigkeit sicherstellen (nur `bash`, `docker`, `python3`, `mktemp`); Verifikation: `shellcheck tests/stack-lifecycle-test.sh` ohne Fehler und kein macOS-spezifisches Kommando im Skript.

## 3. Dokumentation

- [x] 3.1 `HEALTH_WAIT_TIMEOUT` in `env.example` erklären und in `show_usage` von `mintfv.sh` ergänzen; Verifikation: beide Dateien enthalten den Variablennamen mit verständlicher Beschreibung, `docker-compose.yaml` bleibt unverändert.
- [x] 3.2 `AGENTS.md`/`README.md` um Hinweis auf `tests/stack-lifecycle-test.sh` und `MINTFV_ENV_FILE` ergänzen; Verifikation: dokumentierter Aufruf entspricht dem echten Skriptaufruf.

## 4. Verifikation

- [x] 4.1 Lokalen Gesamtlauf `./tests/stack-lifecycle-test.sh` ausführen; Verifikation: Exit 0, keine `Created`- oder `health: starting`-Dienste im Testprojekt, Output nennt alle geprüften Szenarien.
- [ ] 4.2 Nach Push durch den User auf `mintfv` auschecken und denselben Test ausführen; Verifikation: Exit 0, `docker compose ps -a` des Produktivprojekts vor und nach dem Lauf unverändert.
- [x] 4.3 Abschlussprüfung `bash -n mintfv.sh`, `shellcheck mintfv.sh tests/stack-lifecycle-test.sh`, `docker compose config --quiet` und `git status --porcelain`; Verifikation: keine Fehler, keine unerwarteten Änderungen.

## Workflow follow-up

- Nach Abnahme den Change verifizieren und archivieren; die Delta-Spec wird dabei nach `openspec/specs/stack-lifecycle-verification/spec.md` synchronisiert.
