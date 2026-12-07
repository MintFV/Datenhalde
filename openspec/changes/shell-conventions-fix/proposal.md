# Proposal

## Why

Die Shell-Skripte im Repository folgen nicht durchgängig den Vorgaben aus dem `shell`-Skill (Header, `set -eu -o pipefail`, Quoting, `trap cleanup`, `command -v`-Prüfungen, `shellcheck -x`-Cleanliness). Ein `shellcheck -x`-Lauf meldet zahlreiche Findings (unquoted Expansions, `read` ohne `-r`, indirekte Exit-Code-Prüfungen usw.). Da der `shell`-Skill sich künftig ändern kann, sollen die Vorgaben dynamisch aus dem Skill abgeleitet und die Skripte darauf ausgerichtet werden, ohne hart codierte Regelsätze.

## What Changes

- Shellcheck-Findings in allen vorhandenen `.sh`-Skripten beheben (Quoting, Redirect-Reihenfolge, `read -r`, direkte Exit-Code-Prüfungen, `grep -c` statt `grep | wc`).
- Header vereinheitlichen (`#!/bin/sh` + `# shellcheck shell=busybox` für Alpine-Container, `#!/bin/bash` sonst) und `set -eu -o pipefail` ergänzen, wo fehlend.
- Fehlende `trap cleanup EXIT`-Blöcke und `command -v`-Abhängigkeitsprüfungen ergänzen.
- Ausführbarkeits-Bit in git für alle Skripte prüfen/setzen.
- Keine Verhaltensänderung an den Skripten; reines Tooling/Refactor.

## Capabilities

### New Capabilities

- (keine – reines Tooling/Refactor, keine Verhaltensänderung)

### Modified Capabilities

- (keine – keine REQUIREMENTS-Änderung)

## Impact

Betroffene Dateien: alle `*.sh` im Repo (u. a. `mintfv.sh`, `validate.sh`, `setup_influxdb.sh`, `setup_nodered_mqtt_user.sh`, `grafana_auto_share.sh`, `test_mqtt_pipeline.sh`, `tests/run-tests.sh`, `tests/mqtt-acl-smoke.sh`, `tests/stack-lifecycle-test.sh`, `tmp/test-acl.sh`, `selfservice/entrypoint.sh`, `selfservice/mosquitto-reload.sh`). Keine API/DB-Änderungen. CI (`lint`/`unit-tests`/`node-smoke`) unberührt.