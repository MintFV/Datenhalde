# Tasmota MQTT Setup for Umweltbox (MintFV)

Konfigurationsanleitung für Tasmota-Geräte zur Integration in die Umweltbox-Plattform.

---

## 🏗️ MQTT Topic Architektur

Um die Sicherheit und Mandantenfähigkeit über MQTT ACLs (Access Control Lists) zu gewährleisten, nutzen wir eine hierarchische Struktur, die das Gerät an die erste Stelle nach dem Projekt-Präfix setzt.

**Standard:** `umweltbox/{tenant_id}/%topic%/%prefix%/`

`Topic` bleibt dabei die reine Geräte-ID (`uwbox01`). Daraus entsteht
`umweltbox/de-hh-mintfv/uwbox01/tele/...`. ACLs werden also pro Gerät vergeben:
`umweltbox/de-hh-mintfv/uwbox01/#`.

---

## � Quick Setup (Backlog Commands)

### Ersteinrichtung (Neues Gerät)

Für die komplette Ersteinrichtung eines Tasmota-Geräts inkl. WiFi und Gerätenamen:

```text
Backlog Topic uwbox01; FriendlyName uwbox01; DeviceName uwbox01; Hostname uwbox01; SSID1 NWZ-Mint; Password1 XXXXXXXX; AP uwbox01; WifiConfig 4; SetOption55 1; SetOption56 1; WebPassword 0; SaveData
```

**Parameter-Erklärung:**
- `Topic`, `FriendlyName`, `DeviceName`, `Hostname`: Gerätename (z.B. `uwbox01`); der MQTT-Benutzer wird daraus als `{tenant_id}.{device_id}` gebildet (z.B. `de-hh-mintfv.uwbox01`)
- `SSID1`, `Password1`: WiFi-Zugangsdaten
- `AP`: Access Point Name (Fallback-WLAN)
- `WifiConfig 4`: WiFi-Konfigurationsmodus (4 = versuche SSID1, dann AP)
- `SetOption55 1`: mDNS aktivieren
- `SetOption56 1`: WiFi-Scan alle 44 Minuten
- `WebPassword 0`: Web-Interface ohne Passwort (für initiale Einrichtung)
- `SaveData`: Konfiguration speichern

### MQTT-Konfiguration (Bestehendes Gerät)

Für die Integration in die Umweltbox-Plattform (MQTT):

```text
Backlog Topic uwbox01; FullTopic umweltbox/de-hh-mintfv/%topic%/%prefix%/; SetOption4 1; SaveData
```

**Parameter-Erklärung:**
- `Topic`: Eindeutiger Gerätename (siehe Naming-Schema unten)
- `FullTopic`: MQTT-Topic-Struktur für ACL-Kompatibilität
- `SetOption4 1`: Bessere JSON-Ausgabe

---

## �📋 MQTT Konfiguration (Tasmota Web UI)

### Grundeinstellungen (Configuration -> Configure MQTT)

- **Host:** mintfv.peddy.net
- **Port:** 8883 (MQTT over TLS)
- **MQTT TLS:** Enabled
- **User:** de-hh-mintfv.uwbox01
- **Password:** uwbox01pw
- **Topic:** uwbox01
- **Full Topic:** umweltbox/de-hh-mintfv/%topic%/%prefix%/

---

## 💻 Tasmota Console Commands

Kopiere diese Befehle in die Tasmota-Konsole, um die korrekte Struktur sicherzustellen:

```bash
# Device Topic setzen
Topic uwbox01

# Full Topic Struktur anpassen (WICHTIG für ACL Kompatibilität)
FullTopic umweltbox/de-hh-mintfv/%topic%/%prefix%/

# Optionale Optimierungen
SetOption4 1   # Bessere JSON-Ausgabe
SetOption19 0  # Home Assistant Discovery aus (wenn nicht benötigt)
```

---

## 📡 Resultierende Topics

Mit dieser Konfiguration publiziert die Box auf:

- `umweltbox/de-hh-mintfv/uwbox01/tele/SENSOR`   # Sensordaten
- `umweltbox/de-hh-mintfv/uwbox01/tele/STATE`    # Status
- `umweltbox/de-hh-mintfv/uwbox01/cmnd/...`      # Empfang von Befehlen

---

## 🔐 Multi-Tenant / ACL Sicherheit

Die Mosquitto ACL (`mosquitto.acl`) muss für jedes Gerät wie folgt definiert sein:

```text
user de-hh-mintfv.uwbox01
topic write umweltbox/de-hh-mintfv/uwbox01/#
topic read umweltbox/de-hh-mintfv/uwbox01/cmnd/#
topic read $SYS/broker/version
```

*Hinweis: Tasmota nutzt standardmäßig `cmnd` als Prefix für Befehle. Falls in der ACL `commands` steht, muss dies entweder in der ACL auf `cmnd` geändert werden oder in Tasmota via `Prefix3 commands` überschrieben werden.*

---

## 📥 Config-Download aus dem Selfservice

Für einen MQTT-Account mit verknüpftem Tasmota-Gerät erzeugt der Selfservice beim Anlegen oder Ändern des Passworts eine `tasmota_config.txt` und einen QR-Code. Beide enthalten dieselbe `Backlog0`-Zeile mit `Topic {device_id}` und `FullTopic umweltbox/{tenant_id}/%topic%/%prefix%/` und damit genau die Struktur, die oben und in der ACL beschrieben ist.

Das MQTT-Passwort wird nur einmalig angezeigt und wird weder im Selfservice gespeichert noch nachträglich abrufbar. Die Datei und der QR-Code enthalten es im Klartext: nicht teilen und für den Geräte-Einsatz zum Schluss noch ein Web-Passwort setzen.

---

## 🔁 Migration eines Geräts in die neue Struktur

Diese Anleitung beschreibt den Wechsel eines Geräts von der alten flachen Identität
(z. B. `de-hh-mintfv-uwbox23`) auf `{tenant_id}` + `{device_id}`
(z. B. `umweltbox/de-hh-mintfv/uwbox23/...`).

### Voraussetzungen

- Tenant und Gerät sind im Selfservice angelegt.
- Ein MQTT-Account (Rolle Sensor) ist mit dem Gerät verknüpft.
- Die einmaligen Zugangsdaten (`tasmota_config.txt`/QR) liegen vor.
- Ein Backup der Tasmota-Konfiguration existiert (WebUI → Configuration → Backup).

### Schritte

1. **Backup ziehen** und die alten MQTT-Werte notieren (`Topic`, `FullTopic`, `MqttUser`, `MqttHost`).
2. **Neue Config einspielen**: entweder die `Backlog0`-Zeile aus dem Selfservice per Copy&amp;Paste in die Tasmota-Konsole oder die Felder in der MQTT-Konfigurationsseite setzen.
3. **Verbindung prüfen** in der Tasmota-Konsole:
   ```text
   Status 6
   ```
   Der Broker-Status muss „Connected“ zeigen.
4. **Datenfluss prüfen** auf dem Server:
   ```bash
   docker compose exec mosquitto mosquitto_sub -h 127.0.0.1 \
     -t 'umweltbox/{tenant_id}/{device_id}/#' -v -C 5
   ```
5. **Abnahme**:
   - Daten erscheinen unter dem neuen Topic,
   - InfluxDB enthält Punkte mit den neuen Tags `tenant_id` und `device_id`,
   - das Tenant-Dashboard in Grafana zeigt den Sensor,
   - der ACL-Smoketest endet mit `SMOKE_OK`.
6. **Alte Identität erst danach** aus ACL und Passwortdatei entfernen.

### Rollback

Alte `Topic`-/`FullTopic`-/`MqttUser`-Werte wiederherstellen (Backup oder Notizen).
Die alte ACL bleibt bis zum Abschluss des Parallelbetriebs bestehen, daher fließen die
Daten sofort wieder wie vorher.

> Die Anleitung wird bei der Migration von uwbox01 (Task 7.5) an einem realen Gerät
> verifiziert.

## 📚 Weitere Informationen

- **MQTT ACLs:** [mosquitto/README.md](../mosquitto/README.md)
- **Node-RED Flow:** [nodered/README.md](../nodered/README.md)
- **Tasmota Docs:** <https://tasmota.github.io/docs/>
- **Datenblätter hier DHT22:** <https://www.elektronik-kompendium.de/sites/praxis/bauteil_dht22.htm>
