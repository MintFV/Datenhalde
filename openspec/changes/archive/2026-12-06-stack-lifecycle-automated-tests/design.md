# Design

## Context

Die Capability `stack-lifecycle` wurde manuell verifiziert; für eine automatische Wiederholung fehlt ein Test, der auf dem Mac und auf `mintfv` (AlmaLinux)läuft. `mintfv.sh:10` liest fest `.env`, `tests/mqtt-acl-smoke.sh:11` greift direkt darauf zu; `.gitignore` ignoriert `**/.env` und `**/.env.*`, aber nicht `.testenv`. `env.example` ist als Konfigurationsvorlage versioniert und erlaubt Platzhalter. Siehe proposal.md für die Motivation.

## Goals / Non-Goals

**Goals:**

- Ein Skript, das alle Szenarien von `stack-lifecycle` automatisch und deterministisch prüft.
- Kein Zugriff auf die produktive `.env` und keine echten Geheimnisse im Repository.
- Identische Ausführung auf macOS und AlmaLinux ohne Downtime des produktiven Stacks.

**Non-Goals:**

- Änderung des Laufzeitverhaltens von `mintfv.sh` beyond des Env-File-Overrides.
- Stop/Start des realen Produktiv-Stacks durch den Test.
- Einbindung in GitHub Actions oder Playwright; der Test bleibt ein eigenständiges Shell-Skript.
- Neue Abhängigkeiten, die nicht auf beiden Hosts vorhanden sind.

## Decisions

**1. Isoliertes Wegwerf-Projekt statt realem Stack.**

Der Test erzeugt in `mktemp -d` eine minimale Compose-Datei mit einem Upstream-Dienst, einem One-Shot-`certbot-init` und nginx inklusive `depends_on`. Er kopiert `mintfv.sh` in dieses Verzeichnis und ruft dort `recreate`, `stop`, `start` und `status` auf. Der produktive Stack bleibt unberührt. Alternative: `stop`/`start` des echten Stacks — verworfen wegen Downtime und weil CI/Remote-Läufe dann nicht gefahrlos wiederholbar sind.

**2. Statische Prüfung der echten `docker-compose.yaml`.**

Zusätzlich wird die reine Compose-Datei mittels `docker compose config --format json` und `python3` dahingehend geprüft, dass `services.nginx.depends_on` die fünf Upstreams enthält. Alternative: `grep` auf YAML-Zeilen — verworfen, weil Einrückung und Kommentare das Ergebnis spröde machen. `python3` ist im Projekt bereits für Lint/Unit-Tests vorausgesetzt.

**3. `tests/.testenv` wird committet.**

Die Datei enthält ausschließlich Dummy-Werte (z. B. `DOMAIN=test.example.com`, `HEALTH_WAIT_TIMEOUT=5`) und wird nicht von `**/.env*`-Ignorierregeln erfasst. `mintfv.sh` erhält `MINTFV_ENV_FILE` mit Default `.env`; das bestehende Verhalten bleibt damit unverändert. Alternative: `.env` zur Laufzeit anlegen — verworfen, weil genau das in KI-Harnissen blockiert ist.

**4. Fehlerbenennung und Exit-Code.**

Ein `fail()`-Helper gibt den Namen des geprüften Szenarios aus und beendet das Skript mit Exit-Code 1. `set -euo pipefail` sorgt dafür, dass kein Zwischenergebnis übersehen wird. `trap` entfernt das temporäre Verzeichnis auch bei Abbruch.

**5. Dokumentation am bestehenden Ort.**

`HEALTH_WAIT_TIMEOUT` kommt als erklärter Eintrag in `env.example` und als eine Zeile in `show_usage`. Alternative: eigene Doku-Datei oder Kommentar in `docker-compose.yaml` — verworfen, weil die Variable hostseitig ist und Compose sie nicht liest.

## Risks / Trade-offs

- [Temporäres Verzeichnis bleibt bei hartem Abbruch liegen] → `trap ... EXIT` entfernt es; Reste sind harmlos und liegen nur in `/tmp`.
- [Compose-Versionen unterscheiden sich zwischen Mac und AlmaLinux] → nur stabile Befehle (`up -d`, `stop`, `start`, `ps`, `config`); keine `--wait`-Abhängigkeit.
- [`.testenv` könnte versehentlich echte Secrets enthalten] → Datei ist committet und wird im Review geprüft; Test bricht ab, wenn der erwartete Platzhalterwert fehlt.
- [Mini-Projekt bildet nicht alle Dienste ab] → bewusst; die echte Abhängigkeitsstruktur wird statisch geprüft, die Skriptlogik dynamisch.

## Migration Plan

1. Change anlegen und Artefakte erstellen; danach `apply` ausführen.
2. Lokal `./tests/stack-lifecycle-test.sh` ausführen; muss Exit 0 liefern.
3. Committen und vom User pushen lassen; auf `mintfv` auschecken und denselben Test ausführen.
4. Kein Rollback nötig: der Test verändert keine produktiven Container; `MINTFV_ENV_FILE` behält den Default `.env`.
