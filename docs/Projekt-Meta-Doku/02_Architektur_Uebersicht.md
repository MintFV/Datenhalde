# Umweltbox - Architektur-Übersicht

> **⚠️ Status: teils ZIELBILD (Januar 2026).** Die Komponenten „Onboarding-Portal", „Admin-Interface" und „REST API Public Data Access" (Z. 28–31, 44–47, 164–172) sind **nicht implementiert**. Produktiv existiert nur `selfservice/` (Auth + MQTT-Account-CRUD). Die Abfrage im Diagramm verwendet SQL/InfluxQL (InfluxDB 3 Core). Maßgeblich für den Ist-Stand: `docker-compose.yaml`, `selfservice/README.md` und [`10_Doku_Code_Abgleich_2026-11.md`](10_Doku_Code_Abgleich_2026-11.md).

## 🏗️ System-Architektur

Die Umweltbox nutzt eine bewährte IoT-Architektur mit MQTT als zentralem Message Broker, Node-RED für die Datenverarbeitung und InfluxDB für die Zeitreihenspeicherung.

## 📐 Gesamtarchitektur (High-Level)

```mermaid
graph TB
    subgraph "Datenquellen (1500+ Geräte)"
        T[Tasmota<br/>ESP8266/ESP32]
        R[Raspberry Pi<br/>Python/Shell]
        C[Computer<br/>Telegraf/Custom]
    end
    
    subgraph "Zentrale Infrastruktur"
        MQTT[Mosquitto MQTT Broker<br/>Multi-Tenant ACL]
        NR[Node-RED<br/>Generischer Flow]
        INFLUX[(InfluxDB<br/>Zeitreihen-DB)]
    end
    
    subgraph "Visualisierung & Zugriff"
        GRAFANA[Grafana<br/>Dashboards + GeoMap]
        API[REST API<br/>Public Data Access]
    end
    
    subgraph "Verwaltung"
        PORTAL[Onboarding-Portal<br/>Self-Service]
        ADMIN[Admin-Interface<br/>Tenant-Management]
    end
    
    T -->|MQTT| MQTT
    T -.->|HTTP direkt| INFLUX
    R -->|MQTT| MQTT
    C -->|MQTT| MQTT
    
    MQTT -->|Subscribe #| NR
    NR -->|Write| INFLUX
    
    INFLUX --> GRAFANA
    INFLUX --> API
    
    PORTAL -->|Credentials| MQTT
    PORTAL -.->|Tokens (Zielbild)| INFLUX
    ADMIN --> MQTT
    ADMIN --> INFLUX
    
    style MQTT fill:#e74c3c,color:#fff
    style INFLUX fill:#3498db,color:#fff
    style GRAFANA fill:#f39c12,color:#fff
```

## 🔄 Datenfluss (Detailliert)

```mermaid
sequenceDiagram
    participant Sensor as Tasmota/Raspi
    participant MQTT as Mosquitto
    participant NodeRED as Node-RED
    participant InfluxDB as InfluxDB
    participant Grafana as Grafana
    
    Sensor->>MQTT: Publish zu umweltbox/{tenant}/{device}/{cat}/{meas}
    Note over Sensor,MQTT: Payload: {"value": 23.5, "unit": "°C"}
    
    MQTT->>NodeRED: Forward (Wildcard-Subscribe)
    Note over NodeRED: Topic-Parsing + Geo-Enrichment
    
    NodeRED->>InfluxDB: Write Point
    Note over NodeRED,InfluxDB: measurement=umweltbox<br/>tags={tenant, device, category}<br/>fields={value, lat, lon}
    
    Grafana->>InfluxDB: Query (SQL/InfluxQL)
    Note over Grafana,InfluxDB: Zeitbereich, Filter, Aggregation
    
    InfluxDB->>Grafana: Result Set
    Grafana->>Grafana: Render GeoMap/Chart
```

## 🧩 Komponenten-Details

### 1. MQTT Broker (Mosquitto)

**Funktion**: Zentraler Message Broker für alle Sensordaten

**Konfiguration**:
- Port 8883 (TLS verschlüsselt)
- Multi-Tenant ACL (Access Control Lists)
- Persistenz für QoS 1/2

**ACL-Struktur**:
```
user master-admin
topic readwrite #

user {tenant-id}-admin
topic readwrite umweltbox/{tenant-id}/#

user {tenant-id}-{device-id}
topic write umweltbox/{tenant-id}/#
topic read umweltbox/{tenant-id}/{device-id}/cmnd/#
```

### 2. Node-RED

**Funktion**: Generische Datenverarbeitung und Routing

**Hauptflows**:
1. **MQTT→InfluxDB Flow**: Topic-Parsing, Geo-Enrichment, DB-Write
2. **Command Flow**: Downlink-Befehle an Geräte (optional)
3. **Monitoring Flow**: System-Health-Checks

**Generischer Topic-Parser**:
```javascript
// Topic: umweltbox/{tenant}/{device}/{category}/{measurement}
const parts = msg.topic.split('/');
const geo = getGeoCoordinates(parts[1], parts[2]); // Lookup aus Registry

msg.payload = [{
    measurement: "umweltbox",
    tags: {
        tenant_id: parts[1],
        device_id: parts[2],
        category: parts[3],
        sensor_type: parts[4]
    },
    fields: {
        value: parseFloat(msg.payload.value || msg.payload),
        latitude: geo.lat,
        longitude: geo.lon,
        unit: msg.payload.unit || ""
    },
    timestamp: Date.now() * 1000000
}];
return msg;
```

### 3. InfluxDB

**Funktion**: Zeitreihen-Datenbank (InfluxDB 3 Core)

**Struktur (Ist-Stand):**
- **Datenbank `mintfv`**: alle Rohdaten im Measurement `sensors`
- Tags: `tenant_id`, `device_id`, `category`, `sensor_type`
- Field: `value`
- **Keine** v2-Buckets, keine Retention Policies, kein Downsampling implementiert (Zielbild siehe `06_Speicherplanung_und_Downsampling.md`)

**Retention (Zielbild, nicht implementiert):**
- Rohdaten: 30 Tage
- 15-Minuten: 60 Tage
- Stündlich: 275 Tage
- Täglich: ∞

### 4. Grafana

**Funktion**: Visualisierung und Public Dashboards

**Features**:
- GeoMap Panel für räumliche Darstellung
- Time Series für Verläufe
- Heatmaps für Korrelationen
- Public Links (ohne Login)

### 5. Onboarding-Portal

**Funktion**: Self-Service für neue Tenants

**Features**:
- Registrierung (Name, E-Mail, Standort)
- Automatische Credential-Generierung
- Config-Download (YAML für Geräte)
- Dokumentation & Tutorials

## 🔐 Security-Konzept

```mermaid
graph LR
    subgraph "Public Internet"
        DEVICE[IoT-Gerät]
    end
    
    subgraph "DMZ"
        PROXY[Nginx Reverse Proxy<br/>TLS Termination]
    end
    
    subgraph "Internal Network"
        MQTT[Mosquitto<br/>ACL Auth]
        INFLUX[InfluxDB<br/>Token Auth]
        GRAFANA[Grafana<br/>Public Read-Only]
    end
    
    DEVICE -->|TLS 8883| PROXY
    PROXY -->|Internal| MQTT
    MQTT -.->|Localhost| INFLUX
    INFLUX -.->|Localhost| GRAFANA
    PROXY -->|Public HTTPS| GRAFANA
    
    style PROXY fill:#e74c3c,color:#fff
    style MQTT fill:#f39c12,color:#000
    style INFLUX fill:#3498db,color:#fff
```

**MQTT ber TLS (Referenzumgebung mintfv.peddy.net)**:
- Externe Clients verbinden sich verschl sselt mit `mintfv.peddy.net:8883` (MQTTS).
- Nginx terminiert TLS im Stream-Block und leitet die Verbindung intern an `mosquitto:1883` weiter.
- Die Authentifizierung und Topic-ACLs erfolgen im Mosquitto-Broker; nach außen ist nur Port 8883 sichtbar.

**Container-Netzwerk – Ist-Stand**:
- Alle Dienste hängen in einem einzigen Bridge-Netz `mintfv-network` (`172.20.0.0/16`). Das ist einfach zu betreiben, erlaubt aber jedem kompromittierten Container laterale Verbindungen zu allen anderen Diensten.
- Ausnahme: `mosquitto-admin` läuft mit `network_mode: none`; der Reload-Sidecar teilt sich den PID-Namespace mit Mosquitto.

**Geplante Netzwerksegmentierung (Vorschlag, noch nicht umgesetzt)**:

| Netz | Zweck | Mitglieder | Internetzugang |
|---|---|---|---|
| `mintfv-network` (edge) | Web-Tier hinter nginx | nginx, selfservice, grafana, nodered, influxdb, decap-cms | ja (nginx `/assets/`-Proxy, Decap-OAuth) |
| `data` | Zeitreihen-Zugriff | grafana, nodered, influxdb | nein (`internal`) |
| `mqtt` | Broker-Zugriff | mosquitto, nginx (Stream), nodered | nein (`internal`) |
| `mail` | Mailversand | smtp-relay, grafana, selfservice | nein (`internal`) |
| `mcp` | MCP-Server | mcp-grafana, grafana | nein (`internal`) |
| `egress` | Internetzugang | certbot, smtp-relay | ja |

- `certbot-init`, `mosquitto-admin` und `mosquitto-reload` brauchen kein Netz und sollen `network_mode: none` erhalten.
- Ziel: Ein kompromittierter Container (z. B. `mcp-grafana`, `decap-cms`, `smtp-relay`) kann nicht mehr alle Dienste erreichen, sondern nur noch die für seine Aufgabe nötigen.
- Bei der Umsetzung zu beachten: feste Subnetze vergeben und `RELAY_FROM_HOSTS` des SMTP-Relays auf das Mail-Subnetz anpassen (aktuell `172.20.0.0/16`); der Playwright-Runner bleibt auf `mintfv-network`; Abnahme nach dem in `AGENTS.md` dokumentierten Verfahren (`./mintfv.sh stop`/`start`, Endpunkt-Checks, `./tests/mqtt-acl-smoke.sh` → `SMOKE_OK`).


**Sicherheitsmaßnahmen**:
1. TLS für alle MQTT-Verbindungen
2. ACL-basierte Isolation pro Tenant
3. InfluxDB-Tokens mit Bucket-Beschränkung
4. Nginx als Reverse Proxy mit Rate-Limiting
5. Separate Credentials für Write (Sensoren) und Read (Grafana)

## 💾 Hardware-Anforderungen (Zentrale Infrastruktur)

| Komponente | CPU | RAM | Storage | Netzwerk |
|------------|-----|-----|---------|----------|
| **Mosquitto** | 2 Cores | 2 GB | 10 GB | 1 Gbit/s |
| **Node-RED** | 2 Cores | 4 GB | 5 GB | 1 Gbit/s |
| **InfluxDB** | 4 Cores | 16 GB | 500 GB SSD | 1 Gbit/s |
| **Grafana** | 2 Cores | 4 GB | 10 GB | 1 Gbit/s |
| **Onboarding-Portal** | 1 Core | 2 GB | 5 GB | - |
| **GESAMT** | 11 Cores | 28 GB | 530 GB | - |

**Empfehlung**: Ein dedizierter Server oder VM mit 12 Cores, 32 GB RAM, 1 TB SSD

## 🔧 Deployment

Der produktive Stack ist in [`docker-compose.yaml`](../../docker-compose.yaml) definiert (Quelle der Wahrheit, inkl. Security-Hardening: non-root UIDs, `read_only`, `cap_drop: ALL`, Healthchecks). Kernservices im Überblick:

```yaml
services:
  mosquitto:
    image: eclipse-mosquitto:2.0.22
    user: "2003:2100"
    expose:
      - "1883"   # nur intern, extern via nginx:8883 (TLS Stream)
      - "9001"   # WebSocket, nur intern via nginx
    volumes:
      - ./mosquitto/config:/mosquitto/config
      - ./mosquitto/data:/mosquitto/data
      - ./mosquitto/logs:/mosquitto/log

  nodered:
    image: nodered/node-red:4.1.2
    user: "2004:2100"
    expose:
      - "1880"   # nur intern, extern via /nodered/
    volumes:
      - ./nodered/data:/data

  influxdb:
    image: influxdb:3.8.0-core
    user: "2005:2100"
    expose:
      - "8181"   # nur intern, extern via /influxdb/ (InfluxDB 3 Core, kein 8086)
    command:
      - influxdb3
      - serve
      - --node-id=mintfv-node-0
      - --object-store=file
      - --data-dir=/var/lib/influxdb3/data
      - --admin-token-file=/var/lib/influxdb3/tokens/admin.token
    volumes:
      - ./influxdb/data:/var/lib/influxdb3/data
      - ./influxdb/tokens:/var/lib/influxdb3/tokens:ro

  grafana:
    image: grafana/grafana:12.3.1
    user: "2006:2100"
    expose:
      - "3000"   # nur intern, extern via /grafana/
    volumes:
      - ./grafana/data:/var/lib/grafana
```

Externe Erreichbarkeit läuft ausschließlich über nginx (Host-Ports 80/443/8883 → intern 8080/8443/8883).

---

**Erstellt**: Januar 2026  
**Version**: 1.0
