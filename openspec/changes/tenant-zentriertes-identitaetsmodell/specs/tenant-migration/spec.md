# Spec Delta

## Purpose

Beschreibt den behutsamen Umbau von der alten auf die tenant-zentrierte Struktur: Parallelbetrieb, geräteweise Migration inklusive Umkonfiguration, Daten-Duplizierung, Rollback und Rückbau.

## ADDED Requirements

### Requirement: Alt- und Neu-Struktur laufen parallel

Während der Migration SHALL die alte Struktur unverändert weiterlaufen, bis ein Gerät erfolgreich migriert und abgenommen ist. Die Datenerfassung SHALL dabei nicht unterbrochen werden.

#### Scenario: Neues Schema wird aufgebaut

- **WHEN** die neue Struktur für einen Tenant aufgebaut wird
- **THEN** empfängt die alte Struktur weiterhin Daten und die neue wird zusätzlich befüllt

### Requirement: Geräte werden einzeln migriert

Jedes Gerät SHALL einzeln migriert werden. Der tatsächliche Verlauf und die verbleibende Reihenfolge SHALL dokumentiert sein. uwbox01, uwbox22 und uwbox23 sind migriert und abgenommen; uwbox22 wurde nach dem parallelen Aufbau zusätzlich dauerhaft am Gerät umkonfiguriert. uwbox02 SHALL wegen fehlenden Gerätezugriffs nicht migriert werden. Ein Gerät SHALL erst nach Abnahme zur nächsten Stufe zählen.

#### Scenario: Nächstes produktives Gerät

- **WHEN** uwbox01 die Abnahme bestanden hat
- **THEN** folgen uwbox22 (zuerst parallel, dann dauerhaft am Gerät) und uwbox23, jeweils mit eigener Abnahme; uwbox02 bleibt ohne Gerätezugriff aus

#### Scenario: Fehlgeschlagene Abnahme

- **WHEN** die Abnahme für ein Gerät fehlschlägt
- **THEN** wird dieses Gerät zurückgerollt und die nächste Migration pausiert

### Requirement: Workshop-Tests ersetzen keine vollständige Migration

Ein zeitweiser Workshop-Test SHALL NOT als Ersatz für den uwbox22-Aufbau, als vollständige Migration oder als Beginn der Dauerbeobachtung gelten. Die dauerhafte Migration von uwboxsebo SHALL Backfill und erneute vollständige Abnahme nach der Installation vor Ort umfassen.

#### Scenario: Workshop-Gerät noch nicht dauerhaft installiert

- **WHEN** uwboxsebo nur im Workshop mit neuer Identität und InfluxDB-Datenfluss getestet wurde
- **THEN** bleibt die vollständige Migration einschließlich Backfill, erneuter Abnahme und Dauerbeobachtung offen

### Requirement: Geräte werden auf die neue Struktur umkonfiguriert

Die Migration eines Geräts SHALL die Umkonfiguration des Geräts selbst enthalten, mindestens MQTT-Host, Benutzer, Passwort, Topic und FullTopic. Es SHALL eine Anleitung für Tasmota-Geräte geben, die über die bestehende Konfigurationsansicht und den QR-Code hinaus den gesamten Ablauf beschreibt.

#### Scenario: Tasmota umstellen

- **WHEN** ein Tasmota-Gerät auf einen neuen Tenant migriert wird
- **THEN** wird seine MQTT-Konfiguration nach der Anleitung geändert und die Daten erscheinen unter dem neuen Topic

### Requirement: Historische Daten werden mit neuen Tags dupliziert

Da InfluxDB-Tags unveränderlich sind, SHALL historischen Punkten bei einem Tenant-Wechsel als Kopie mit dem neuen `tenant_id`-Tag geschrieben werden. Die Originaldaten SHALL während des Rollback-Fensters erhalten bleiben.

#### Scenario: Tenant-Wechsel von uwbox01

- **WHEN** uwbox01 dem privaten Tenant zugeordnet wird
- **THEN** liegen seine historischen Punkte zusätzlich mit dem neuen `tenant_id`-Tag vor und die alten Punkte bleiben lesbar

### Requirement: Jedes Gerät hat feste Abnahmekriterien

Ein Gerät SHALL erst als migriert gelten, wenn das neue MQTT-Topic Daten empfängt, neue Punkte in InfluxDB geschrieben werden, das zugehörige Dashboard den Sensor anzeigt und der ACL-Smoketest erfolgreich ist.

#### Scenario: Abnahme vollständig

- **WHEN** alle vier Kriterien für ein Gerät erfüllt sind
- **THEN** wird das Gerät als migriert markiert

#### Scenario: Dashboard fehlt

- **WHEN** Daten ankommen, aber kein Dashboard den Sensor zeigt
- **THEN** gilt die Migration als nicht abgenommen

### Requirement: Ein Rollback pro Gerät ist möglich

Innerhalb des Parallelbetriebs SHALL ein migriertes Gerät auf die alte Konfiguration und die alten Daten zurückgestellt werden können, ohne andere Geräte zu beeinflussen.

#### Scenario: Rollback nach Fehler

- **WHEN** ein Gerät nach der Migration fehlerhafte Daten liefert
- **THEN** wird es auf die alte MQTT-Konfiguration zurückkonfiguriert und die alten Daten werden weiter verwendet

### Requirement: Die Altstruktur wird nach einem Monat zurückgebaut

Nach einem Monat unauffälligen Betriebs SHALL die alte Struktur zurückgebaut und ihre Daten SHALL archiviert, nicht gelöscht werden. Der Rückbau SHALL erst nach ausdrücklicher Bestätigung erfolgen.

#### Scenario: Rückbau nach Wartefrist

- **WHEN** alle Geräte einen Monat ohne Auffälligkeit migriert sind
- **THEN** werden alte Topics, ACL-Einträge und Passwd-Identitäten entfernt und die Altdaten archiviert

#### Scenario: Rückbau vor Ablauf

- **WHEN** der Rückbau vor Ablauf der Frist versucht wird
- **THEN** wird er ohne Bestätigung nicht ausgeführt

#### Scenario: Workshop ohne Dauerbetrieb

- **WHEN** ein Gerät nur zeitweise im Workshop getestet wurde
- **THEN** beginnt seine Monatsfrist erst nach vollständiger Abnahme und tatsächlichem Dauerbetrieb

### Requirement: Anleitungen richten sich an beide Zielgruppen

Für die Migration SHALL eine Anleitung für Tenant-Admins und eine für das Betriebsteam existieren. Beide SHALL Umkonfiguration, Abnahme, Rollback und Ansprechwege beschreiben.

#### Scenario: Tenant-Admin migriert selbst

- **WHEN** ein Tenant-Admin die Anleitung befolgt
- **THEN** kann er die Umkonfiguration seines Geräts durchführen und die Abnahme selbst prüfen
