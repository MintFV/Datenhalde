# Betriebsanleitung Tenant-Migration

Stand: 17.12.2026

## Zweck und Geltung

Diese Anleitung beschreibt den Betriebsablauf für die geräteweise Umstellung von der
alten flachen MQTT-Identität auf das tenant-zentrierte Modell. Sie richtet sich an den
Plattformbetreiber und ergänzt die geräteseitige Anleitung für Tenant-Admins in
[docs/TASMOTA_SETUP.md](../TASMOTA_SETUP.md) sowie die technische Backfill-Referenz in
[13_Migration_und_Backfill.md](13_Migration_und_Backfill.md).

Grundsätze:

- immer nur ein Gerät gleichzeitig umstellen;
- alte Topics, ACL-/Passwd-Identitäten und InfluxDB-Punkte während des gesamten
  Rollback-Fensters erhalten;
- vor dem echten Backfill immer einen Dry-Run durchführen;
- ein Gerät erst nach allen vier Abnahmekriterien als migriert betrachten;
- nach einer fehlgeschlagenen Abnahme oder einem Rollback keine weitere Migration
  beginnen;
- Altstruktur und Altdaten erst nach einem Monat unauffälligem Betrieb aller migrierten
  Geräte, ausdrücklicher Bestätigung und vorheriger Archivierung zurückbauen.

## Verantwortlichkeiten und Ansprechwege

| Rolle | Verantwortung |
|---|---|
| Tenant-Admin | Wartungsfenster abstimmen, Tasmota-Backup und alte MQTT-Werte sichern, Gerät umkonfigurieren, `Status 6` und erste Topic-Sichtprüfung durchführen |
| Plattform-Admin / Betreiber | Freigabe des Ablaufs, Plattform-Backups, neue Identität und ACL, Backfill, InfluxDB-/Grafana-Nachweise, ACL-Smoketest, Rollback-Entscheidung und Protokoll |
| Betreiber als Reviewer | Betriebsanleitung und später jeden Rückbau nach Monatsfrist ausdrücklich bestätigen |

Fachlicher Kontakt und Eskalation: [TENANT_ADMIN.md – Eskalation](../TENANT_ADMIN.md#eskalation).
Bei Ausfall der WebUI oder fehlerhaften Admin-Rollen gilt
[12_Notfallzugang.md](12_Notfallzugang.md). Passwörter, Tokens und Session-Daten werden
nicht in Protokolle, Tickets oder dieses Repository kopiert.

## Verbindliche Reihenfolge und aktueller Planabgleich

Die derzeitige OpenSpec-Spezifikation schreibt diese Reihenfolge fest:

1. uwbox22: neue Struktur und Datenfluss aufbauen, **ohne** Geräteumkonfiguration;
2. uwbox01: erstes umkonfiguriertes Gerät;
3. uwbox23;
4. uwbox02.

Der reale Stand weicht davon ab:

| Gerät | Stand 17.12.2026 | Bewertung |
|---|---|---|
| uwbox22 | Datenfluss weiterhin in der alten Struktur | Task 7.4 bleibt offen |
| uwbox01 | neuer Tenant und neuer Account, Backfill, Dashboard, aktueller InfluxDB-Datenfluss und ACL-/Influx-Canary nachgewiesen | migriert und abgenommen |
| uwboxsebo | am 15.12.2026 im Workshop mit neuer Identität und 669 InfluxDB-Punkten getestet; noch nicht dauerhaft vor Ort installiert | zusätzlicher Workshop-Test, kein Ersatz für einen geplanten Task und noch kein Beginn der Dauerbeobachtung |
| uwbox23 | Datenfluss weiterhin in der alten Struktur | Task 7.6 bleibt offen |
| uwbox02 | Datenfluss weiterhin in der alten Struktur | Task 7.7 bleibt offen |

Die zusätzliche Workshop-Inbetriebnahme von uwboxsebo und die vorgezogene Migration von
uwbox01 sind vor weiteren produktiven Cutovers in den OpenSpec-Artefakten abzubilden.
Diese Betriebsanleitung ändert die Spezifikation nicht selbst.

## Zeitfenster und Vorbereitung

Für jedes Gerät vorab eintragen:

| Feld | Eintrag |
|---|---|
| Gerät / alter Tenant / neuer Tenant | vor Ausführung eintragen |
| Geplanter Beginn und Endzeitpunkt (UTC) | vor Ausführung eintragen |
| Tenant-Admin / Betreiber | vor Ausführung eintragen |
| Tasmota `TelePeriod` | vor Ausführung eintragen; Standard: 300 Sekunden |
| Backfill-Zeitraum und Cutoff | vor Ausführung eintragen |
| Entscheidung Go / No-Go | vor Ausführung eintragen |

Für Backfill und Geräte-Cutover können getrennte Fenster sinnvoll sein. Nach dem Cutover
soll die erste Abnahme mindestens zwei vollständige Telemetrieintervalle umfassen.

Vor Beginn:

1. `docker compose ps` und öffentliche Health-Endpunkte prüfen.
2. Selfservice-Datenbank sowie Mosquitto-Passwd/ACL sichern. Das Tasmota-Backup und die
   alten Werte für `MqttHost`, `MqttPort`, `MqttUser`, `MqttPassword`, `Topic` und
   `FullTopic` liegen beim verantwortlichen Tenant-Admin.
3. Einen Datenbank-Snapshot der alten InfluxDB-Struktur nach `BACKUP.md` sicherstellen;
   der Backfill ersetzt ausdrücklich kein Backup.
4. Neuen Tenant, Gerät und Sensor-Account im Selfservice prüfen. Die einmaligen
   Zugangsdaten sind verfügbar, aber nicht im Betriebsprotokoll enthalten.
5. Alten Datenfluss als Baseline festhalten: letzte MQTT-Verbindung, letzte InfluxDB-
   Punkte und bisheriges Dashboard.
6. InfluxDB-Ressourcen und Query-Umfang prüfen. Query-File- oder Memory-Limits werden
   nicht allein zur Beschleunigung einer Abnahmeabfrage verändert; erforderliche
   Overrides gehören in ein eigenes freigegebenes Migrationsfenster nach Kapitel
   „Query-Dateilimit“ der Backfill-Referenz.

## Durchführung

### 1. Neue Struktur ohne Geräteänderung aufbauen

Für den vorgelagerten uwbox22-Schritt die neue Tenant-/Gerätestruktur und den
vorgesehenen parallelen Datenpfad aufbauen, ohne die Tasmota-Konfiguration zu ändern.
Der alte Datenfluss muss ununterbrochen weiterlaufen. Anschließend alten und neuen
Datenpfad getrennt nachweisen. Dieser Schritt ist noch offen und darf nicht durch die
bereits erfolgte Migration eines anderen Geräts ersetzt werden.

### 2. Historie vor dem Cutover kopieren

Den Backfill nach [13_Migration_und_Backfill.md](13_Migration_und_Backfill.md) zunächst
mit `--dry-run`, danach echt ausführen. Start, Cutoff, Fenstergröße sowie gelesene und
verifizierte Punktzahlen protokollieren. Das Ziel darf durch bereits vorhandene oder
parallel eingehende Punkte mehr Punkte enthalten als die Quelle; weniger Zielpunkte im
gleichen Fenster sind ein Abbruchfehler.

Bei uwbox01 wurde der Cutover historisch vor dem Backfill durchgeführt und die Historie
bis zum notierten Umschaltzeitpunkt unmittelbar nachgezogen. Für die folgenden Geräte
ist die oben beschriebene Reihenfolge „Backfill vor Cutover“ verbindlich. Ein später
erforderlicher Delta-Backfill wird separat protokolliert.

### 3. Gerät umstellen

Die geräteseitigen Schritte in [docs/TASMOTA_SETUP.md](../TASMOTA_SETUP.md) ausführen
und den tatsächlichen Umschaltzeitpunkt notieren. Die alte ACL und der alte
Passworteintrag bleiben bestehen. Andere Geräte werden nicht verändert.

### 4. Abnahme

Alle vier Kriterien sind Pflicht:

| Kriterium | Erwarteter Nachweis |
|---|---|
| Neues MQTT-Topic | Erfolgreiche Verbindung mit der neuen Identität und empfangene Nachrichten unter `umweltbox/{tenant_id}/{device_id}/#`; keine wiederholten `not authorised`-Meldungen |
| Neue InfluxDB-Punkte | Punkte nach dem Cutover mit erwartetem `tenant_id` und `device_id`, erster und letzter Zeitstempel sowie Anzahl protokollieren |
| Dashboard | Zugehöriges Tenant-Dashboard zeigt das Gerät und aktuelle Sensorwerte; Zugriff eines fremden Tenants bleibt verweigert |
| ACL-Smoketest | `./tests/mqtt-acl-smoke.sh` endet mit `SMOKE_OK`; die Ausgabe weist den gerätespezifischen Canary und dessen InfluxDB-Prüfung ausdrücklich als `PASS` aus |

Große Sichtprüfungen in InfluxDB in begrenzte Zeitfenster aufteilen. Ein Fehler wegen
`exceeding the file limit` ist kein bestandener Abnahmenachweis.

### 5. Parallelbetrieb und Protokoll

Nach bestandener Abnahme alten und neuen Datenbestand erhalten. Beobachtungsbeginn,
Auffälligkeiten und weitere Backfills gerätespezifisch festhalten. Erst danach mit dem
nächsten Gerät der aktualisierten, freigegebenen Reihenfolge fortfahren.

## Abbruchkriterien

Die Migration wird gestoppt und gegebenenfalls zurückgerollt, wenn mindestens eines
der folgenden Ereignisse eintritt:

- wiederholte Authentifizierungs- oder ACL-Fehler mit der neuen Identität;
- keine neuen Punkte nach zwei vollständigen Telemetrieintervallen;
- fehlendes oder falsch gefiltertes Dashboard;
- fehlgeschlagener ACL-Smoketest oder fehlender gerätespezifischer Canary-Nachweis;
- weniger verifizierte Zielpunkte als Quellpunkte im selben Backfill-Fenster;
- InfluxDB-OOM, Restart-Schleife oder Beeinträchtigung des alten Datenflusses;
- unerwartete Änderung an einem anderen Gerät oder Tenant.

## Geräte-Rollback

1. Weitere Migrationen stoppen und Zeitpunkt, Gerät und Fehlerbild notieren.
2. Das Tasmota-Backup beziehungsweise die gesicherten alten Werte vollständig
   wiederherstellen: `MqttHost`, `MqttPort`, `MqttUser`, `MqttPassword`, `Topic` und
   `FullTopic`.
3. Sicherstellen, dass die alte ACL- und Passwd-Identität weiterhin vorhanden ist;
   fehlt sie, ist das ein Fehler im Parallelbetrieb und vor dem Cutover zu korrigieren.
4. Altes Topic, alte InfluxDB-Tags und das bisherige Dashboard prüfen. Der Datenfluss
   muss wieder auf dem alten Pfad laufen, andere Geräte dürfen nicht beeinflusst sein.
5. ACL-Smoketest erneut ausführen und Ergebnis protokollieren.
6. Neue ACL-/Passwd-Identitäten und neue historische Punkte vorerst erhalten. Ihre
   Bereinigung ist eine separate, freizugebende Maßnahme.
7. Ursache, Gegenmaßnahme und Entscheidung des Betreibers dokumentieren. Erst nach
   dieser Freigabe darf ein neuer Migrationsversuch beginnen.

Ein OOM-Abbruch, eine Wiederholung des Backfills oder ein InfluxDB-Recovery ist **kein**
Geräte-Rollback. Task 7.8 ist erst erfüllt, wenn dieser Ablauf einmal real an einem
Gerät durchgespielt und mit den Prüfergebnissen dokumentiert wurde.

## Monatsbeobachtung, Archivierung und Rückbau

Die einmonatige Beobachtung beginnt pro Gerät erst nach vollständiger Abnahme und
tatsächlichem Dauerbetrieb. Der globale Rückbau beginnt frühestens einen Monat nach der
letzten erfolgreichen Gerätemigration.

| Gerät | Beobachtungsbeginn | Frühester Monatsabschluss |
|---|---|---|
| uwbox01 | 13.12.2026 nach Migration; aktuelle Abnahme am 17.12.2026 erneut bestätigt | 13.01.2027, sofern später migrierte Geräte die globale Frist nicht verlängern |
| uwboxsebo | erst nach dauerhafter Installation vor Ort und erneuter Abnahme | einen Monat nach diesem tatsächlichen Beginn |
| uwbox22 / uwbox23 / uwbox02 | noch nicht begonnen | einen Monat nach der jeweiligen Abnahme; global entscheidend ist das späteste Datum |

Vor jedem Rückbau:

1. Beobachtungsmatrix aller Geräte ohne offene Auffälligkeit abschließen.
2. Archivort und Archivformat festlegen und einen lesbaren Probekatalog der Altdaten
   erzeugen. Diese beiden Punkte sind im OpenSpec-Design noch offen und müssen vor der
   Ausführung entschieden werden.
3. Ausdrückliche Bestätigung des Betreibers mit Datum und Umfang einholen.
4. Erst danach alte Topics, ACL-Einträge und Passwd-Identitäten entfernen; Altdaten
   archivieren, nicht löschen.
5. Health-Checks, MQTT- und InfluxDB-Datenfluss, Dashboards und ACL-Smoketest erneut
   prüfen und das Rückbauprotokoll ablegen.

## Protokollvorlage pro Gerät

```text
Gerät / Lauf-ID:
Alter Tenant / neuer Tenant / device_id:
Verantwortliche Personen:
Wartungsfenster (UTC):
Backups geprüft (DB / Passwd+ACL / Tasmota / InfluxDB):
Backfill Dry-Run und echte Punktzahlen:
Cutover-Zeitpunkt:
MQTT-Nachweis:
InfluxDB-Nachweis (Anzahl / erster / letzter Punkt):
Dashboard-Nachweis:
ACL-Smoketest inklusive gerätespezifischem Canary:
Entscheidung: abgenommen / zurückgerollt / offen
Rollback-Grund und Ergebnis (falls zutreffend):
Beginn und Ende der Monatsbeobachtung:
Review und Datum des Betreibers:
```

## Review dieser Betriebsanleitung

- Status: **Review abgeschlossen und freigegeben**
- Reviewer: Betreiber
- Datum: 18.12.2026
- Ergebnis / gewünschte Änderungen: Freigabe ohne weitere Änderungsauflagen

Mit diesem dokumentierten Review ist Task 7.2 abgeschlossen.
