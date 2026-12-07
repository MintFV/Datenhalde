# Tasks

## 1. shellcheck-Findings beheben

- [x] 1.1 `validate.sh`: `$DOMAIN`-Expansionen quoten und `grep -c` statt `grep | wc` einsetzen; `shellcheck -x validate.sh` clean
- [x] 1.2 `test_mqtt_pipeline.sh`: Redirect-Reihenfolge korrigieren, unnötiges `$` in Arithmetik entfernen; `shellcheck -x` clean
- [x] 1.3 `setup_influxdb.sh`: `$?`-Prüfungen durch direkte `if`-Bedingungen ersetzen, `read -r` verwenden; `shellcheck -x` clean
- [x] 1.4 `setup_nodered_mqtt_user.sh`: `$?`-Prüfung und `read -r` beheben, ungenutzte Variable entfernen; `shellcheck -x` clean
- [x] 1.5 `tests/run-tests.sh`: `$TEST_CMD` quoten; `shellcheck -x` clean
- [x] 1.6 `tests/mqtt-acl-smoke.sh`: `$SYS/...`-Quoting prüfen/korrigieren; `shellcheck -x` clean
- [x] 1.7 `grafana_auto_share.sh`: Command-Substitutionen/Expansionen quoten; `shellcheck -x` clean
- [x] 1.8 `tmp/test-acl.sh`: `grep -q`-in-Pipe mit `pipefail` beheben, `local`-Maskierung auflösen; `shellcheck -x` clean

## 2. Header, set, trap, Abhängigkeitsprüfungen

- [x] 2.1 Header in allen `.sh` vereinheitlichen (BusyBox vs. Bash) und `set -eu -o pipefail` ergänzen; visuelle Prüfung + `shellcheck -x`
- [x] 2.2 Fehlende `trap cleanup EXIT`-Blöcke ergänzen, wo Skripte Ressourcen erzeugen; `shellcheck -x`
- [x] 2.3 Fehlende `command -v`-Abhängigkeitsprüfungen ergänzen; `shellcheck -x`

## 3. Executable-Bit und Syntax

- [x] 3.1 Executable-Bit in git für alle `.sh` prüfen/setzen (`git update-index --chmod=+x`); `git ls-files -s '*.sh'` prüfen
- [x] 3.2 Syntax-Check aller Skripte (`sh -n`/`bash -n`) erfolgreich

## 4. Gesamtverifikation

- [x] 4.1 `find . -name '*.sh' ... | xargs shellcheck -x` ohne Findings; Ergebnis dokumentieren

## Workflow follow-up

- Archive the change after the project's review requirements are satisfied.