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

1. **Backup ziehen** und die alten MQTT-Werte sicher notieren: `MqttHost`, `MqttPort`,
   `MqttUser`, `MqttPassword`, `Topic` und `FullTopic`. Passwörter gehören nicht in
   Tickets, Protokolle oder dieses Repository.
2. **Historie kopieren**: Vor dem Cutover den Backfill nach
   [13_Migration_und_Backfill.md](Projekt-Meta-Doku/13_Migration_und_Backfill.md)
   zunächst als Dry-Run und danach echt ausführen. Start, Ende und verglichene
   Punktzahlen protokollieren; die Originaldaten bleiben unverändert.
3. **Neue Config einspielen**: entweder die `Backlog0`-Zeile aus dem Selfservice per
   Copy&amp;Paste in die Tasmota-Konsole oder die Felder in der
   MQTT-Konfigurationsseite setzen. Den Umschaltzeitpunkt notieren.
4. **Verbindung prüfen** in der Tasmota-Konsole:
   ```text
   Status 6
   ```
   Der Broker-Status muss „Connected“ zeigen. Wiederholte `not authorised`-Meldungen
   sind ein Abbruchkriterium, kein erfolgreicher Verbindungstest.
5. **Datenfluss prüfen** auf dem Server:
   ```bash
   docker compose exec mosquitto mosquitto_sub -h 127.0.0.1 \
     -t 'umweltbox/{tenant_id}/{device_id}/#' -v -C 5
   ```
6. **Abnahme**:
   - Daten erscheinen unter dem neuen Topic,
   - InfluxDB enthält neue Punkte mit den neuen Tags `tenant_id` und `device_id`,
   - das Tenant-Dashboard in Grafana zeigt den Sensor,
   - `./tests/mqtt-acl-smoke.sh` endet mit `SMOKE_OK` und das Protokoll weist den
     gerätespezifischen Canary ausdrücklich als geprüft aus.
7. **Parallelbetrieb fortsetzen**: Die alte Identität in ACL und Passwortdatei bleibt
   während des gesamten Rollback-Fensters erhalten. Sie wird frühestens einen Monat
   nach unauffälligem Betrieb aller migrierten Geräte und nur nach ausdrücklicher
   Bestätigung durch den Betreiber entfernt.

### Bewährter Weg über die WebUI

Bei uwbox22 kamen MQTT-Backlogs nicht an, weil das Gerät offline war; danach
antwortete der Tasmota-Webserver auf keine Seite mehr. Folgender Ablauf hat
funktioniert:

1. Zuerst das Passwort für `{tenant_id}.{device_id}` auf dem Server setzen und den
   Mosquitto-Reload auslösen. Das Passwort wird nicht in Doku, Tickets oder Logs
   geschrieben.
2. Wenn die WebUI hängt, über das alte MQTT-Command-Topic `Restart 1` senden. Danach
   ist die WebUI wieder erreichbar.
3. Status mit dem kleinen HTTP-Kommando-Endpunkt abfragen; dieser antwortet auch,
   wenn große HTML-Seiten hängen:
   ```bash
   curl -sS 'http://{geraet}.local/cm?cmnd=Status%206'
   curl -sS 'http://{geraet}.local/cm?cmnd=Topic'
   curl -sS 'http://{geraet}.local/cm?cmnd=FullTopic'
   ```
4. Alle Werte in einem Schritt setzen und mit `SaveData` dauerhaft speichern:
   ```text
   Backlog MqttHost mintfv.peddy.net; MqttPort 8883; MqttUser {tenant_id}.{device_id}; MqttPassword {passwort}; MqttClient {device_id}; Topic {device_id}; FullTopic umweltbox/{tenant_id}/%topic%/%prefix%/; MqttTLS 1; TelePeriod 300; SaveData
   ```
   Der Aufruf erfolgt URL-kodiert über `--data-urlencode`, damit `%topic%` und
   `%prefix%` nicht vom Browser oder der Shell verändert werden.
5. Gerät neu starten und `Status 6`, `Topic` und `FullTopic` erneut abfragen. Alle
   Werte müssen erhalten sein und `MqttCount` muss größer als 0 sein. Erst danach
   den Datenfluss in InfluxDB prüfen.
6. Ein per MQTT retainiert gesendeter Backlog mit Passwort muss nach dem Versuch
   sofort wieder gelöscht werden, falls das Gerät ihn nicht empfangen hat.

Der vollständige Betriebsablauf mit Verantwortlichkeiten, Wartungsfenster,
Abbruchkriterien und Protokollvorlage steht in
[14_Migration_Betriebsanleitung.md](Projekt-Meta-Doku/14_Migration_Betriebsanleitung.md).

### Rollback

Das Tasmota-Backup beziehungsweise die gesicherten Notizen einspielen und dabei alle
alten MQTT-Werte wiederherstellen: `MqttHost`, `MqttPort`, `MqttUser`, `MqttPassword`,
`Topic` und `FullTopic`. Die alte ACL und der alte Passworteintrag bleiben während des
Parallelbetriebs erhalten, daher kann das Gerät sofort wieder auf dem alten Pfad senden.

Danach altes Topic, alte InfluxDB-Tags und das bisherige Dashboard prüfen und den
ACL-Smoketest erneut ausführen. Neue historische Punkte werden nicht gelöscht. Nach
einem Rollback bleibt die Migration weiterer Geräte pausiert, bis Ursache und
Gegenmaßnahme dokumentiert sind. Ein Backfill-Abbruch oder InfluxDB-Recovery ist kein
Geräte-Rollback und ersetzt dessen einmaligen Praxisnachweis nicht.

### Ansprechweg und Eskalation

Der Tenant-Admin führt Backup, Geräteumstellung und erste Sichtprüfung durch. Für
Backfill, ACL-/Passwd-Prüfung, InfluxDB-Nachweise, Grafana-Freigaben und den
ACL-Smoketest wird der Plattform-Admin hinzugezogen. Kontakt und Eskalation stehen in
[TENANT_ADMIN.md](TENANT_ADMIN.md#eskalation), der technische Notfallweg in
[12_Notfallzugang.md](Projekt-Meta-Doku/12_Notfallzugang.md).

### Durchspiel- und Abnahmeprotokoll uwbox01

Die Erstmigration von uwbox01 erfolgte am 13.12.2026. Die folgende nachträgliche
Kontrolle vom 17.12.2026 prüft die Schritte dieser Anleitung gegen den realen Stand;
ein erneuter Cutover wurde dabei nicht durchgeführt.

- [x] Neuer privater Tenant `de-hh-privat-peddy`, Gerät `uwbox01` und Sensor-Account
  `de-hh-privat-peddy.uwbox01` sind in der Selfservice-Datenbank verknüpft.
- [x] Die neue ACL beschränkt das Gerät auf
  `umweltbox/de-hh-privat-peddy/uwbox01/#`; die alte Identität bleibt für das
  Rollback-Fenster erhalten.
- [x] Der Mosquitto-Verbindungslog weist erfolgreiche Verbindungen mit der neuen
  Identität seit dem 13.12.2026 nach.
- [x] Der Backfill umfasst nachweislich 235.980 gelesene, geschriebene und verifizierte
  historische Punkte bis zum Umschaltzeitpunkt `2026-12-13T18:44:02`.
- [x] InfluxDB enthält aktuelle Punkte mit den neuen Tags: am 17.12.2026 waren es 864
  Punkte im zurückliegenden 24-Stunden-Fenster, letzter Punkt `2026-12-17T15:44:50.130`.
- [x] `grafana/dashboards/uwbox01-dashboard.json` filtert auf
  `tenant_id = 'de-hh-privat-peddy'` und `device_id = 'uwbox01'`.
- [x] ACL-Smoketest am 17.12.2026 mit `PASS: ACL uwbox01 (neu)`,
  `PASS: InfluxDB uwbox01 (18 Punkte)` und abschließendem `SMOKE_OK`.

## 📚 Weitere Informationen

- **MQTT ACLs:** [mosquitto/README.md](../mosquitto/README.md)
- **Node-RED Flow:** [nodered/README.md](../nodered/README.md)
- **Tasmota Docs:** <https://tasmota.github.io/docs/>
- **Datenblätter hier DHT22:** <https://www.elektronik-kompendium.de/sites/praxis/bauteil_dht22.htm>
