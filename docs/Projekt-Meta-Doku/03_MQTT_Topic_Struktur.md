# Umweltbox - MQTT Topic-Struktur

> **⚠️ Status: teils ZIELBILD.** Die Topic-Hierarchie `umweltbox/{tenant}/{device}/{category}/{measurement}` ist produktiv in Node-RED implementiert. Die ACLs werden vom Selfservice in `selfservice/app/mqtt/service.py` erzeugt: Rollen `admin`, `sensor`, `nodered`, Befehle unter `cmnd/`, MQTT-Usernamen nach `{tenant_id}.{device_id}` bzw. `{tenant_id}.{role}` (case-insensitive eindeutig). Maßgeblich für den Ist-Stand: `openspec/specs/mqtt-access-control/spec.md` und `10_Doku_Code_Abgleich_2026-11.md`.

## 📡 Topic-Hierarchie

Die Topic-Struktur ist so designed, dass sie:
- **Generisch parsbar** ist (automatische Verarbeitung in Node-RED)
- **Multi-Tenancy** unterstützt (isolierte Bereiche pro Organisationseinheit)
- **Erweiterbar** ist (neue Kategorien/Sensoren ohne Änderung)
- **Lesbar** bleibt (Menschen können Topics verstehen)

## 🗂️ Standard-Topic-Format

```
umweltbox/{tenant-id}/{device-id}/{category}/{measurement}
```

### Pfadvertrag

- `umweltbox` ist der Plattform-Namespace (Wurzel). Er bleibt vorerst fest; eine Verallgemeinerung für andere Anwendungsfälle wäre eine eigene Migration.
- Danach folgen immer `{tenant_id}` und `{device_id}` – für alle Gerätetypen gleich.
- Tasmota-Geräte hängen darunter ihre eigenen Präfixe: `tele/`, `stat/`, `cmnd/`.
- Generische Geräte (Raspberry Pi, Telegraf, ESP ohne Tasmota) hängen `{category}/{measurement}` an.
- Tasmota-Beispiel: `umweltbox/de-hh-mintfv/uwbox23/tele/SENSOR` mit `Topic uwbox23` und `FullTopic umweltbox/de-hh-mintfv/%topic%/%prefix%/`.
- Generisches Beispiel: `umweltbox/de-hh-mintfv/raspi4/environment/temperature`.

Node-RED entscheidet anhand des Pfadmusters, nicht anhand einzelner Geräte, welcher Verarbeitungspfad greift.

**Präfixe:** Sensor-/Telemetriewerte gehören unter `tele/`, Befehle unter `cmnd/`. In der Migrationsphase werden beide Präfixe gelesen und auf dieselben Influx-Tags normalisiert, damit die Darstellung unabhängig vom Präfix ist. Nach der Migration ist `cmnd/` für Sensorwerte falsch.

### Komponenten erklärt

| Ebene | Beschreibung | Beispiele | Regex-Validierung |
|-------|--------------|-----------|-------------------|
| **umweltbox** | Namespace (fix) | `umweltbox` | `^umweltbox$` |
| **tenant-id** | Organisationseinheit | `de-hh-gs-altona`, `de-by-gym-max-planck` | `^[a-z]{2}-[a-z]{2}-[a-z0-9-]+$` |
| **device-id** | Eindeutige Geräte-ID | `esp01`, `raspi-42`, `sds011-a` | `^[a-z0-9-]+$` |
| **category** | Messkategorie | `environment`, `airquality`, `system`, `weather` | `^[a-z]+$` |
| **measurement** | Konkrete Messgröße | `temperature`, `humidity`, `pm25`, `cpu_temp` | `^[a-z0-9_]+$` |

## 📋 Tenant-ID Namenskonvention

### Format für Organisationen (Empfohlen)

```
{land}-{bundesland}-{schultyp}-{schulname}[-{einheit}]
```

**Beispiele**:
- `de-hh-gs-altona` (Grundschule Altona, Hamburg)
- `de-by-gym-max-planck` (Gymnasium Max Planck, Bayern)
- `de-nrw-rs-koeln-klasse10a` (Realschule Köln, Klasse 10a)
- `de-be-ag-klima` (Arbeitsgruppe Klima, Berlin)

### Format für Privatpersonen

```
{land}-{bundesland}-privat-{username}
```

**Beispiele**:
- `de-hh-privat-peddy` (Privatperson Peddy, Hamburg)
- `de-hh-privat-julien` (Privatperson Julien, Hamburg)
- `de-sh-privat-sebo` (Privatperson Sebastian, Schleswig-Holstein)

**Besonderheiten für Privatpersonen:**
- Strukturell ein normaler Tenant mit einem Admin-Konto – kein eigenes Datenmodell
- Der Slug wird aus einem selbst gewählten Username oder auf Wunsch aus der E-Mail-Adresse gebildet; die Wahl wird vor der Erzeugung mit Vorschau erklärt
- MQTT-Usernamen folgen auch hier `{tenant_id}.{device_id}` bzw. `{tenant_id}.{role}`

**Eindeutigkeit und Kollisionen:**
- Tenant-IDs sind global eindeutig. Existiert die Wunsch-ID bereits, wird bei institutionellen Tenants die Stadt eingefügt: `de-{bundesland}-{stadt}-{typ}-{name}`. Die zuerst vergebene ID bleibt unverändert.
- Die Tenant-ID ist in Phase 1 unveränderlich. Umbenennungen laufen über eine dokumentierte Migrationsprozedur.
- Groß-/Kleinschreibung ist bei Handles und MQTT-Usernamen für die Eindeutigkeit unerheblich (case-insensitive), die gewählte Schreibweise bleibt aber sichtbar.

### Komponenten

| Teil | Kürzel | Bedeutung | Beispiele |
|------|--------|-----------|-----------|
| **Land** | de | Deutschland (fix) | `de` |
| **Bundesland** | hh, by, nrw | ISO-ähnlich | `hh` (Hamburg), `by` (Bayern), `nrw` (Nordrhein-Westfalen) |
| **Schultyp** | gs, gym, rs, ag | Abkürzung | `gs` (Grundschule), `gym` (Gymnasium), `rs` (Realschule), `ag` (AG) |
| **Schulname** | altona, max-planck | Sprechend | Kleinbuchstaben, Bindestriche erlaubt |
| **Einheit** (optional) | klasse10a, ag-physik | Optional | Bei Bedarf für Sub-Tenants |

### Bundesländer-Kürzel

| Bundesland | Kürzel | Bundesland | Kürzel |
|------------|--------|------------|--------|
| Baden-Württemberg | bw | Niedersachsen | ni |
| Bayern | by | Nordrhein-Westfalen | nrw |
| Berlin | be | Rheinland-Pfalz | rp |
| Brandenburg | bb | Saarland | sl |
| Bremen | hb | Sachsen | sn |
| Hamburg | hh | Sachsen-Anhalt | st |
| Hessen | he | Schleswig-Holstein | sh |
| Mecklenburg-Vorpommern | mv | Thüringen | th |

## 📊 Kategorien & Messgrößen

### 1. Environment (Umweltdaten)

**Topic-Pattern**: `umweltbox/{tenant}/{device}/environment/{measurement}`

| Measurement | Beschreibung | Einheit | Beispiel-Payload |
|-------------|--------------|---------|------------------|
| `temperature` | Lufttemperatur | °C | `{"value": 23.5}` |
| `humidity` | Luftfeuchtigkeit | % | `{"value": 65.2}` |
| `pressure` | Luftdruck | hPa | `{"value": 1013.25}` |
| `co2` | CO2-Konzentration | ppm | `{"value": 850}` |
| `voc` | Flüchtige organische Verbindungen | ppb | `{"value": 120}` |

### 2. Airquality (Luftqualität)

**Topic-Pattern**: `umweltbox/{tenant}/{device}/airquality/{measurement}`

| Measurement | Beschreibung | Einheit | Sensor-Beispiel |
|-------------|--------------|---------|-----------------|
| `pm25` | Feinstaub PM2.5 | µg/m³ | SDS011, PMS5003 |
| `pm10` | Feinstaub PM10 | µg/m³ | SDS011, PMS5003 |
| `pm100` | Feinstaub PM10.0 | µg/m³ | PMS5003 |
| `aqi` | Air Quality Index | Index | Berechnet |

### 3. Weather (Wetterdaten)

**Topic-Pattern**: `umweltbox/{tenant}/{device}/weather/{measurement}`

| Measurement | Beschreibung | Einheit | Sensor-Beispiel |
|-------------|--------------|---------|-----------------|
| `precipitation` | Niederschlag | mm/h | Kipplöffel |
| `wind_speed` | Windgeschwindigkeit | m/s | Anemometer |
| `wind_direction` | Windrichtung | ° | Windfahne |
| `uv_index` | UV-Index | Index | UV-Sensor |

### 4. System (System-Metriken)

**Topic-Pattern**: `umweltbox/{tenant}/{device}/system/{measurement}`

| Measurement | Beschreibung | Einheit | Quelle |
|-------------|--------------|---------|--------|
| `cpu_temp` | CPU-Temperatur | °C | Raspberry Pi, Tasmota |
| `cpu_load` | CPU-Auslastung | % | Linux-System |
| `disk_usage` | Festplattennutzung | % | Linux-System |
| `uptime` | Betriebszeit | Sekunden | System |
| `rssi` | WLAN-Signalstärke | dBm | ESP8266/ESP32 |

## 💬 Payload-Format

### Standard-JSON-Format

```json
{
  "value": 23.5,
  "unit": "°C",
  "timestamp": 1704288000000
}
```

**Felder**:
- `value` (required): Der Messwert als Float
- `unit` (optional): Einheit als String
- `timestamp` (optional): Unix-Timestamp in Millisekunden (wird sonst von Node-RED ergänzt)

### Erweiterte Payloads (mit Geo-Daten)

Für mobile Geräte:
```json
{
  "value": 850,
  "unit": "ppm",
  "geo": {
    "lat": 53.5511,
    "lon": 9.9937,
    "alt": 12.0
  }
}
```

### Multi-Value Payloads

Wenn ein Gerät mehrere Werte gleichzeitig sendet (z.B. BME280):
```json
{
  "temperature": 23.5,
  "humidity": 65.2,
  "pressure": 1013.25
}
```

**Node-RED muss dieses in separate InfluxDB-Points aufteilen!**

## 🔍 Topic-Beispiele (Real)

### Tasmota ESP32 mit BME280 (Umweltsensor)

```
umweltbox/de-hh-gs-altona/esp-klassenraum-3b/environment/temperature
Payload: {"value": 22.8, "unit": "°C"}

umweltbox/de-hh-gs-altona/esp-klassenraum-3b/environment/humidity
Payload: {"value": 58.3, "unit": "%"}

umweltbox/de-hh-gs-altona/esp-klassenraum-3b/environment/pressure
Payload: {"value": 1015.2, "unit": "hPa"}
```

### Raspberry Pi mit SDS011 (Feinstaubsensor)

```
umweltbox/de-by-gym-max-planck/raspi-schulhof/airquality/pm25
Payload: {"value": 15.2, "unit": "µg/m³"}

umweltbox/de-by-gym-max-planck/raspi-schulhof/airquality/pm10
Payload: {"value": 23.7, "unit": "µg/m³"}
```

### Computer mit Telegraf (System-Monitoring)

```
umweltbox/de-nrw-rs-koeln/pc-informatik-01/system/cpu_temp
Payload: {"value": 59.3, "unit": "°C"}

umweltbox/de-nrw-rs-koeln/pc-informatik-01/system/cpu_load
Payload: {"value": 42.5, "unit": "%"}
```

### Mobile Messstation (mit GPS)

```
umweltbox/de-be-ag-klima/mobile-01/environment/temperature
Payload: {
  "value": 18.5,
  "unit": "°C",
  "geo": {"lat": 52.5200, "lon": 13.4050}
}
```

## 🚫 Was gehört NICHT ins Topic?

Folgende Informationen gehören **in den Payload**, nicht ins Topic:

- ❌ Messwerte
- ❌ Einheiten
- ❌ Zeitstempel
- ❌ Geo-Koordinaten (außer als Tag in InfluxDB)
- ❌ Status-Flags

**Warum?** Topics sollten stabil sein und nur Metadaten enthalten. Werte ändern sich ständig.

## 📝 ACL-Mapping

### Organisationen (Multi-User-Modell)

#### Tenant-Admin (Lese-/Schreibzugriff auf alle Geräte des Tenants)

```
user de-hh-gs-altona.admin
topic readwrite umweltbox/de-hh-gs-altona/#
topic read $SYS/broker/version
```

#### Sensor (Schreibzugriff nur für eigene Topics)

```
user de-hh-gs-altona.esp01
topic write umweltbox/de-hh-gs-altona/esp01/#
topic read umweltbox/de-hh-gs-altona/esp01/cmnd/#
topic read $SYS/broker/version
```

#### Node-RED (Lesezugriff auf alle Tenant-Topics)

```
user de-hh-gs-altona.nodered
topic read umweltbox/de-hh-gs-altona/#
topic read $SYS/broker/version
```

> **Ist-Stand (Selfservice):** Die ACLs werden von `selfservice/app/mqtt/service.py` erzeugt. Die Rollen sind `admin` (readwrite auf `umweltbox/{tenant}/#`), `sensor` (write auf `umweltbox/{tenant}/{device}/#`, read auf `.../cmnd/#`) und `nodered` (read-only auf `umweltbox/{tenant}/#`). MQTT-Usernamen werden ausschließlich aus Tenant und Gerät bzw. Rolle gebildet; freie Usernamen sind nicht mehr möglich. Unbekannte Rollen und Sensoren ohne Gerät werden abgewiesen (fail-closed). Geräte-IDs sind pro Tenant eindeutig, dürfen aber in verschiedenen Tenants identisch sein.

### Privatpersonen (Single-User-Modell)

#### Privatperson (Voller Zugriff auf eigenen Namespace)

```
user de-hh-privat-peddy.admin
topic write umweltbox/de-hh-privat-peddy/#
topic read  umweltbox/de-hh-privat-peddy/#
topic read $SYS/broker/version
```

**Vorteile:**
- Einfacher: Nur ein User-Account pro Person
- Flexibler: Person kann beliebig viele Geräte hinzufügen
- Keine Commands-Namespace-Einschränkung
- Geeignet für private Umweltboxen und Hobby-Projekte

## 🔧 Validierung in Node-RED

Beispiel-Flow zum Validieren von Topics:

```javascript
// Topic-Validierung
const topicRegex = /^umweltbox\/([a-z]{2}-[a-z]{2}-[a-z0-9-]+)\/([a-z0-9-]+)\/([a-z]+)\/([a-z0-9_]+)$/;
const match = msg.topic.match(topicRegex);

if (!match) {
    node.error("Invalid topic format: " + msg.topic);
    return null;
}

msg.tenant_id = match[1];
msg.device_id = match[2];
msg.category = match[3];
msg.measurement = match[4];

return msg;
```

---

**Erstellt**: Januar 2026  
**Version**: 1.0
