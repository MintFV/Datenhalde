# Mosquitto MQTT Broker

**Version:** Eclipse Mosquitto 2.0.22  
**Container:** mintfv-mosquitto (UID 2003:2100)  
**Ports:** 1883 (MQTT, intern), 9001 (WebSocket, intern), 8883 (MQTT TLS via nginx)

---

## 🏗️ Architektur

### Multi-Tenant Setup
```
Client → nginx:8883 (TLS) → mosquitto:1883 (plain)
        └─ ACL-basierte Tenant-Isolation
        └─ Passwort-Authentifizierung
```

**Tenant-Namespaces:**
- `umweltbox/{tenant}/#` – alle Geräte- und Rollen-Topics eines Tenants
- MQTT-Benutzernamen: `{tenant}.{device}` für Geräte bzw. `{tenant}.{role}` für `admin` und `nodered`

### Konfiguration
```
mosquitto/
├── config/
│   ├── mosquitto.conf      # Haupt-Konfiguration
│   ├── mosquitto.passwd    # Passwort-Hashes (git-ignored)
│   └── mosquitto.acl       # ACL-Regeln (git-ignored)
├── data/                   # Persistence (git-ignored)
└── logs/                   # Logs (git-ignored)
```

---

## 🔑 Authentifizierung

**ACL-System:** Pattern-based Access Control
- Admin: Vollzugriff auf alle Topics
- Tenant: Namespace-isoliert (Read/Write nur eigener Namespace)
- Sensoren: Write-Zugriff nur auf das eigene Geräte-Topic + Command-Read
- Monitoring: Read-Only $SYS topics

**Demo-Credentials:** Siehe [mosquitto/README.md](mosquitto/README.md#-multi-tenant-credentials-demo)

### Passwörter verwalten

```bash
# Neuen User anlegen oder Passwort ändern (interaktiv)
docker compose exec mosquitto mosquitto_passwd /mosquitto/config/mosquitto.passwd username

# Passwort direkt setzen (nicht-interaktiv)
docker compose exec mosquitto mosquitto_passwd -b /mosquitto/config/mosquitto.passwd username password

# User löschen
docker compose exec mosquitto mosquitto_passwd -D /mosquitto/config/mosquitto.passwd username
```

**Wichtig:** Mosquitto lädt Passwort/ACL-Dateien erst nach einem `SIGHUP`. Der Sidecar `mosquitto-reload` übernimmt das automatisch, wenn das Selfservice-Portal Änderungen macht. Bei manuellen Änderungen einen Reload auslösen:

```bash
# Reload via Sidecar-Trigger (bevorzugt, wie im Selfservice-Portal)
docker compose exec selfservice sh -c 'echo "manual" > /app/reload/reload.trigger'

# Alternativ: Container-Neustart (kurze Unterbrechung)
docker compose restart mosquitto
```

**Beispiel:**

```bash
# master-admin Passwort ändern
docker compose exec mosquitto mosquitto_passwd /mosquitto/config/mosquitto.passwd master-admin
# Passwort eingeben: master2024!
```

---

## 🚀 Quick Start

```bash
# Status prüfen
docker compose ps mosquitto
docker compose logs -f mosquitto

# Test-Publikation (Sensor kann auf beliebige Topics im Tenant schreiben)
mosquitto_pub -h mintfv.peddy.net -p 8883 \
  -u de-hh-gs-altona.esp01 -P sensor01 \
  -t "umweltbox/de-hh-gs-altona/esp01/tele/SENSOR" -m "22.5"

# ACL-Tests
./tmp/test-acl.sh
```

---

## 🔄 Selfservice-Integration

MQTT-Accounts können auch über das **Selfservice-Portal** (`/selfservice/`) verwaltet werden. Benutzer registrieren sich selbst und können eigene MQTT-Accounts erstellen, Passwörter ändern und Accounts löschen.

### Mosquitto-Reload Sidecar

Der Container `mosquitto-reload` (UID 2003:2100) überwacht ein Shared Volume und sendet `SIGHUP` an den Mosquitto-Broker, wenn das Selfservice-Portal Änderungen an `mosquitto.passwd` oder `mosquitto.acl` vornimmt.

```bash
# Sidecar-Status prüfen
docker compose logs mosquitto-reload --tail=10

# Manuellen Reload auslösen
docker compose exec selfservice sh -c 'echo "manual" > /app/reload/reload.trigger'
```

Weitere Details: [selfservice/README.md](../selfservice/README.md)

---

## 📚 Weitere Informationen

- **Setup & Credentials:** [mosquitto/README.md](mosquitto/README.md)
- **ACL Troubleshooting:** [mosquitto/README.md#-troubleshooting](mosquitto/README.md#-troubleshooting)
- **Integration:** [mosquitto/README.md#-integration](mosquitto/README.md#-integration)
- **Test-Suite:** [tmp/test-acl.sh](tmp/test-acl.sh)
- **Upstream Docs:** [Eclipse Mosquitto](https://mosquitto.org/documentation/)
