# InfluxDB 3 Core

Time-Series Datenbank für Sensor-Daten, Metriken & Logs.

**Version:** 3.8.0 (influxdb:3-core)  
**Container:** mintfv-influxdb (UID 2005:2100)  
**URL:** https://mintfv.peddy.net/influxdb/ (API only)  
**Port:** 8181 (intern)  
**APIs:** v1 (InfluxQL), v2 (Compatibility), v3 (SQL)

---

## 🏗️ Architektur

### APIs
- **v3 (SQL):** Native InfluxDB 3 Query Language
- **v2 (Compatibility):** InfluxQL für Migration
- **v1 (Legacy):** Line Protocol Write

### Datenstruktur
```
influxdb/
├── data/
│   ├── influxd.bolt       # Meta-Datenbank
│   ├── engine/            # Query Engine
│   └── mintfv-node-0/     # Node-Daten
│       ├── wal/           # Write-Ahead Log
│       └── catalog/       # Table Metadata
├── tokens/
│   └── admin.token        # Operator-Token (JSON, git-ignored)
└── plugins/               # Extensions
```

---

## 🚀 Quick Start

### Status prüfen
```bash
docker compose ps influxdb
docker compose logs -f influxdb
```

### Operator-Token für CLI
```bash
export INFLUX_TOKEN=$(docker compose exec influxdb cat /var/lib/influxdb3/tokens/admin.token | jq -r '.token')
```
Der Wert wird nie ausgegeben. Er dient nur der Token-Verwaltung und CLI-Abfragen; Dienste erhalten ihn nicht.

## 🔐 Tokens und Rotation

> **Wichtig:** InfluxDB 3 Core unterstützt keine rechtebegrenzten Tokens. Alle hier benannten Tokens sind Admin-Tokens mit vollen Rechten (`*:*:*`). Die Trennung ermöglicht getrennte Rotation und Widerruf, **keine** erzwungene Read-Only-/Write-Only-Berechtigung.

| Variable | Token-Name | Zweck |
|---|---|---|
| `INFLUXDB_TOKEN` | `mintfv-setup` | CLI- und Setup-Skripte |
| `INFLUXDB_GRAFANA_TOKEN` | `mintfv-grafana` | Grafana-Datasource (Leseabfragen) |
| `INFLUXDB_NODERED_TOKEN` | `mintfv-nodered` | Node-RED (Schreibpfad) |
| `influxdb/tokens/admin.token` | `_admin` | Operator-Token: erzeugen, rotieren, widerrufen |

**Benannten Token erzeugen / rotieren** (Wert nur in `.env` schreiben, nie ausgeben). Wichtig: `--format text` liefert farbigen Menschenlesetext, nicht den rohen Token – immer `--format json | jq -r '.token'` verwenden. Beim Löschen fragt die CLI interaktiv `yes` ab.

```bash
OP=$(docker compose exec influxdb cat /var/lib/influxdb3/tokens/admin.token | jq -r '.token')
NEW=$(docker compose exec influxdb influxdb3 create token --admin \
  --name 'mintfv-grafana' --token "$OP" --format json | jq -r '.token')
export NEW
python3 - <<'PY'
import os
from pathlib import Path
p = Path('.env')
key = 'INFLUXDB_GRAFANA_TOKEN'
lines = p.read_text().splitlines()
p.write_text('\n'.join(f'{key}={os.environ["NEW"]}' if l.startswith(f'{key}=') else l for l in lines) + '\n')
PY
unset NEW OP
```

Anschließend den betroffenen Dienst neu erzeugen (`docker compose up -d --force-recreate grafana` bzw. `nodered`), die Funktion prüfen und erst danach den alten benannten Token widerrufen:

```bash
OP=$(docker compose exec influxdb cat /var/lib/influxdb3/tokens/admin.token | jq -r '.token')
printf 'yes\n' | docker compose exec influxdb influxdb3 delete token --token-name 'mintfv-grafana' --token "$OP"
docker compose exec -e OP="$OP" influxdb influxdb3 show tokens --token "$OP" --format json | jq -r '.[].name'
```

`--expiry` ist optional (z. B. `10d`, `1y`); ohne Angabe läuft der Token nicht ab. Der Operator-Token `_admin` wird **nie** widerrufen.

---

## 📊 Datenbank-Operationen

### Datenbank erstellen
```bash
docker compose exec influxdb influxdb3 create database mintfv
```

### Datenbanken auflisten
```bash
docker compose exec influxdb influxdb3 database list
```

### Datenbank löschen
```bash
docker compose exec influxdb influxdb3 database delete mintfv
```

---

## ✍️ Daten schreiben

### Via CLI (Line Protocol)
```bash
docker compose exec influxdb influxdb3 write --database mintfv \
  "temperature,location=room temp=23.5"
```

### Smoketest-Ergebnisse

`tests/mqtt-acl-smoke.sh` und die GitHub-Action veröffentlichen Ergebnisse per MQTT unter `smoketest/mintfv-smoketest/results/prod` bzw. `.../results/ci`. Node-RED schreibt daraus Punkte in dieselbe Datenbank `mintfv`, Measurement `smoketest_results`. Ein Lauf erzeugt je einen Punkt für `check=acl`, `check=mqtt`, `check=canary` und `check=overall`. Felder sind `ok` (0/1) und beim Canary zusätzlich `canary_count` (Punkte aus uwbox23 in 30 Minuten). Jeder Punkt trägt `source=prod` oder `source=ci`; CI-Punkte zusätzlich `run_id`, `sha` und `ref`. Fehlschläge werden mit `ok=0` gespeichert; Token und MQTT-Passwort erscheinen weder in Feldern noch im Log.

```bash
docker compose exec influxdb influxdb3 query -d mintfv \
  'SELECT time, "check", source, ok, canary_count FROM smoketest_results ORDER BY time DESC LIMIT 20'

docker compose exec influxdb influxdb3 query -d mintfv \
  'SELECT time, "check", run_id, sha, ref, ok FROM smoketest_results WHERE source = '\''ci'\'' ORDER BY time DESC LIMIT 20'
```

### Via HTTP API (v2 Compatibility) – historisch

> **Hinweis:** Die v2-Kompatibilitäts-API mit `bucket=`-Parameter ist kein 3-Core-Zielpfad. Produktiv schreibt Node-RED über `/api/v3/write_lp?db=mintfv&precision=ns` (siehe `nodered/data/flows.json`). Das Beispiel dient nur der Migration.

```bash
export INFLUX_TOKEN=$(docker compose exec influxdb cat /var/lib/influxdb3/tokens/admin.token | jq -r '.token')

curl -X POST "https://mintfv.peddy.net/influxdb/api/v2/write?bucket=mintfv&org=InfluxDB" \
  -H "Authorization: Token $INFLUX_TOKEN" \
  -H "Content-Type: text/plain" \
  --data-raw 'temperature,location=room temp=23.5'
```

### Via HTTP API (v1 InfluxQL)
```bash
curl -X POST "https://mintfv.peddy.net/influxdb/write?db=mintfv" \
  -H "Authorization: Bearer $INFLUX_TOKEN" \
  -d 'temperature,location=room temp=23.5'
```

---

## 🔍 Daten abfragen

### SQL Query (v3)
```bash
docker compose exec influxdb influxdb3 query --database mintfv \
  "SELECT * FROM temperature ORDER BY time DESC LIMIT 10"
```

### InfluxQL Query (v1)
```bash
curl "https://mintfv.peddy.net/influxdb/query?db=mintfv&q=SELECT%20*%20FROM%20temperature%20LIMIT%2010" \
  -H "Authorization: Token $INFLUX_TOKEN"
```

### Via Grafana
Siehe [../grafana/README.md](../grafana/README.md) für Data Source Setup.

---

## 💾 Persistence & Backup

### Daten-Verzeichnis
```
./influxdb/
├── data/              # HAUPTDATEN - REGELMÄSSIG SICHERN!
│   ├── influxd.bolt   # Meta-Datenbank
│   ├── engine/        # Query Engine
│   └── mintfv-node-0/ # Node-Daten, WAL, Catalog
├── tokens/            # Operator-Token (git-ignored)
└── plugins/           # Extensions
```

### Backup erstellen

> **Hinweis:** InfluxDB 3 Core bietet kein `influxdb3 backup`; `influx backup` ist ein v2-Befehl. Maßgeblich ist der Dateisystem-Snapshot von `./influxdb/data/`. Die Variante unten ist konsistent (Container gestoppt); `BACKUP.md` nutzt `rsync` gegen dieselben Daten im laufenden Betrieb.

```bash
# Stoppe InfluxDB
docker compose stop influxdb

# Backup erstellen
tar -czf influxdb-backup-$(date +%Y%m%d).tar.gz ./influxdb/data/

# Starte InfluxDB
docker compose start influxdb
```

### Restore
```bash
docker compose stop influxdb
rm -rf ./influxdb/data/*
tar -xzf influxdb-backup-YYYYMMDD.tar.gz
docker compose start influxdb
```

---

## 🧪 Health Check

### API Check
Nur `/health` ist auth-frei; der nginx-Pfad `/influxdb/health` erfordert ein Token. Die Validierung nutzt daher den internen Endpoint ohne Token:

```bash
docker compose exec -T influxdb curl -fsS http://localhost:8181/health
# Expected: OK
```

### Container Check
```bash
docker compose exec influxdb influxdb3 ping
# Expected: OK
```

---

## 🔗 Integration

### Grafana Data Source
```
Type: InfluxDB
URL: http://influxdb:8181
Query Language: SQL oder InfluxQL
Organization: InfluxDB
Token: ${INFLUXDB_GRAFANA_TOKEN}
Database: mintfv
```

### Node-RED (heutiger Schreibpfad)
Der Flow nutzt keinen InfluxDB-Node, sondern einen HTTP-Request-Node:

```
URL: http://influxdb:8181/api/v3/write_lp?db=mintfv&precision=ns
Authorization: Bearer ${INFLUXDB_NODERED_TOKEN}
Content-Type: text/plain
Measurement: sensors
Tags: tenant_id, device_id, category, sensor_type
Field: value
```

### Python (influxdb-client)
```python
from influxdb_client_3 import InfluxDBClient3

client = InfluxDBClient3(
    host='mintfv.peddy.net',
    token='YOUR_SETUP_TOKEN',
    database='mintfv',
    org='InfluxDB'
)

# Write
client.write("temperature,location=room temp=23.5")

# Query
table = client.query("SELECT * FROM temperature LIMIT 10")
print(table)
```

---

## ⚠️ Troubleshooting

### Problem: Token nicht gefunden oder abgelaufen
```bash
OP=$(docker compose exec influxdb cat /var/lib/influxdb3/tokens/admin.token | jq -r '.token')
docker compose exec -e OP="$OP" influxdb influxdb3 show tokens --token "$OP" --format json | jq -r '.[].name'
```
Fehlt ein zweckgebundener Token, erzeugen und rotieren wie oben beschrieben und die `.env` aktualisieren. Geht der Operator-Token selbst verloren, muss die Tokendatei neu erzeugt werden – danach sind alle benannten Tokens neu anzulegen. Token-Werte dabei nie ausgeben.

### Problem: Datenbank nicht erreichbar
```bash
# Container-Status
docker compose ps influxdb

# Logs
docker compose logs influxdb | tail -30

# Health Check
curl http://localhost:8181/health
```

### Problem: Keine Write-Permission
```bash
# Permissions prüfen
ls -la ./influxdb/data/

# Sollte UID 2005 gehören
sudo chown -R 2005:2100 ./influxdb/data/
```

---

## 📚 Weitere Informationen

- **Operator-Token:** `./influxdb/tokens/admin.token` (JSON, git-ignored); zweckgebundene Tokens stehen in `.env`
- **Data:** `./influxdb/data/` (Backup wichtig!)
- **CLI:** [InfluxDB CLI Docs](https://docs.influxdata.com/influxdb/latest/reference/cli/)
- **Line Protocol:** [Syntax Reference](https://docs.influxdata.com/influxdb/latest/reference/syntax/line-protocol/)
- **Grafana:** [../grafana/README.md](../grafana/README.md)
