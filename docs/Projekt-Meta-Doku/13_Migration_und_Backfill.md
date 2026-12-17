# Migration von Tenant-Messdaten (InfluxDB 3 Core)

Diese Datei ist die technische Referenz für den InfluxDB-Backfill. Der verbindliche
Gesamtablauf einschließlich Wartungsfenster, Abbruch und Geräte-Rollback steht in
[14_Migration_Betriebsanleitung.md](14_Migration_Betriebsanleitung.md), die
geräteseitigen Schritte in [docs/TASMOTA_SETUP.md](../TASMOTA_SETUP.md).

## Ziel

Messpunkte eines Geräts von der alten flachen MQTT-Identität auf die neuen Tags
`tenant_id`/`device_id` kopieren, ohne Altdaten zu löschen.

## Voraussetzungen

- Neue Geräte-Identität ist im Selfservice angelegt. Für den bevorzugten Backfill vor
  dem Cutover wird der geplante Cutoff notiert. Bei einem bereits erfolgten Cutover wie
  uwbox01 wird stattdessen der tatsächliche Umschaltzeitpunkt verwendet (hier
  `2026-12-13T18:44:02`).
- InfluxDB 3 Core: Tags sind unveränderlich, `INSERT INTO ... SELECT` wird nicht
  unterstützt. Es wird daher gelesen und als Line Protocol neu geschrieben.
- `tools/tenant_data_migration.py` im Checkout.
- Admin-Token: `influxdb/tokens/admin.token` (JSON, Feld `token`).
- Docker-Netz `mintfv_data`, Image `mintfv-selfservice`.

## Query-Dateilimit

Die Historie liegt in sehr vielen Parquet-Dateien (uwbox01: ~45.900). Ohne
Anhebung blockiert InfluxDB Queries mit „exceeding the file limit“. Temporär
setzen (Override-Datei, z. B. `/tmp/mintfv-migration/influx-override.yaml`):

```yaml
services:
  influxdb:
    environment:
      INFLUXDB3_QUERY_FILE_LIMIT: "2000"
    deploy:
      resources:
        limits:
          memory: 4g
```

```bash
cd /home/peddy/mintfv
docker compose -f docker-compose.yaml -f /tmp/mintfv-migration/influx-override.yaml up -d --force-recreate influxdb
```

1 GiB Memory-Limit führte beim WAL-Replay zu OOMKills; 4 GiB liefen stabil.

**Memory-Limit bis zum Abschluss aller Migrationen auf 4 GiB lassen.**
Danach zurück auf 1 GiB. Bei erneutem OOM das Limit in 500-MB-Schritten
erhöhen, bis InfluxDB stabil startet. Die Query-Limit-Override wird nach der
Migration entfernt und InfluxDB normal neu erstellt.

## Ausführung

Immer erst Dry-Run, dann echt:

```bash
docker run --rm --network mintfv_data \
  -v /home/peddy/mintfv/tools:/tools:ro \
  -v /home/peddy/mintfv/influxdb/tokens/admin.token:/run/secrets/influx.token:ro \
  --user 2005:2100 --entrypoint python \
  mintfv-selfservice /tools/tenant_data_migration.py \
  --base-url http://influxdb:8181 --token-file /run/secrets/influx.token \
  --old-tenant de-hh-mintfv-uwbox01 --new-tenant de-hh-privat-peddy --new-device uwbox01 \
  --start 2025-12-01 --end 2026-12-13T18:44:02 --days 7 --dry-run
```

Für den echten Lauf `--dry-run` weglassen. `--user 2005:2100` ist nötig, weil die
Token-Datei `600 2005:mintfvdc` gehört.

## Verifikation

- Das Skript vergleicht nach jedem 7-Tage-Fenster die geschriebenen Zeilen mit
  `count(*)` unter den neuen Tags im selben Zeitfenster und bricht ab, wenn das Ziel
  weniger Punkte enthält. Zusätzliche Zielpunkte sind zulässig, etwa durch parallel
  eingehende Live-Daten oder einen wiederholten Lauf.
- Stichprobe über das InfluxDB-CLI im Container, z. B. für ein Fenster
  `2026-04-27..05-04`: alt `n=30.240`, neu `n=30.240`.
- Prüfen, dass die alte Tag-Kombination weiterhin existiert (Rollback-Fenster).

## Sicherheit und Rollback

- Es wird nur in die neuen Tags geschrieben; Altdaten bleiben unverändert.
- Der Lauf ist idempotent (gleiche Serie + Zeit wird überschrieben) und kann
  wiederholt werden; bereits geschriebene Fenster werden nicht doppelt gezählt.
- Keine Änderung an ACL, Passwörtern oder Gerätekonfiguration.
- Bei OOM/Restart-Schleife sofort abbrechen, InfluxDB erholen lassen, dann
  restliche Fenster erneut migrieren.

## Ergebnis uwbox01 (bewiesen)

- Zeitraum: `2025-12-01` bis Umschaltung `2026-12-13T18:44:02`.
- 235.980 Punkte gelesen, 235.980 geschrieben und verifiziert.
- Zwei Läufe: 184.218 Punkte bis zum OOM-Abbruch, 51.762 nach Recovery.
- Erster Fehlschlag: InfluxDB OOM (1 GiB) und ungültiger `Accept`-Header
  (`application/json, text/csv`); beides behoben.

## Wiederverwendung für uwbox22/23/02

Gleiches Verfahren, nur `--old-tenant`, `--new-tenant`, `--new-device`, `--start`
und den jeweiligen Umschaltzeitpunkt anpassen. uwbox01 wechselte zusätzlich den
Tenant; bei den anderen Boxen bleibt der Tenant `de-hh-mintfv` und es ändert sich
nur die Gerätezuordnung.
