# Proposal

## Why

Die Verifikation des Changes `stack-lifecycle` erfolgte manuell (lokaler Zyklus, Produktivlauf, Smoketest) und ist nicht automatisch wiederholbar. Automatisierte Tests scheitern bisher an der harten `.env`-Abhängigkeit, die in vielen KI-Harnissen bewusst blockiert wird; außerdem ist der konfigurierbare `HEALTH_WAIT_TIMEOUT` nur im Code sichtbar.

## What Changes

- Neues Skript `tests/stack-lifecycle-test.sh`: prüft die Szenarien der Capability `stack-lifecycle` in einem isolierten Wegwerf-Compose-Projekt (`recreate`, `stop`, `start`, `status`, Fehlerfall) und statisch die `depends_on`-Reihenfolge in `docker-compose.yaml`; bei Abweichung Exit-Code ungleich 0.
- Versioniertes `tests/.testenv` ausschließlich mit Dummy-Werten. `mintfv.sh` erhält einen Override `MINTFV_ENV_FILE` (Default `.env`), damit Tests nie die produktive `.env` lesen müssen.
- `HEALTH_WAIT_TIMEOUT` wird in `env.example` erklärt und in der `show_usage`-Hilfe von `mintfv.sh` ergänzt; keine eigene Doku-Datei und kein Eintrag in `docker-compose.yaml`.
- Der Test ist auf macOS und auf `mintfv.peddy.net` (AlmaLinux) ausführbar. Für die Remote-Ausführung wird der committete Stand vom User gepusht und auf dem Server ausgecheckt; der Test verändert keinen produktiven Container.
- **BREAKING:** nein. Das bestehende Laufzeitverhalten bleibt unverändert; `MINTFV_ENV_FILE` ergänzt nur eine Option.

## Capabilities

### New Capabilities

- `stack-lifecycle-verification`: Anforderungen an eine automatisch ausführbare, reproduzierbare und geheimnisfreie Verifikation der Stack-Lifecycle-Szenarien auf verschiedenen Hosts.

### Modified Capabilities

- Keine.

## Impact

- `mintfv.sh`, `env.example`, neue Dateien unter `tests/`, `AGENTS.md`/`README.md` (Hinweis auf Testdatei und Env-Override).
- Keine Änderung an `docker-compose.yaml`-Laufzeitwerten, kein Produktiv-Stop/Start durch den Test.
- Remote-Ausführung erfordert einen Push durch den User; danach Checkout auf `mintfv` und Testlauf dort.
