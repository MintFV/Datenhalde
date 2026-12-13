# Spec Delta

## MODIFIED Requirements

### Requirement: Backlog-Zeile folgt dem Live-Topic-Schema

Die erzeugte Datei SHALL genau eine `Backlog0`-Zeile mit `MqttHost`, `MqttPort 8883`, `MqttUser`, `MqttPassword`, `MqttClient`, `Topic {device_id}`, `FullTopic umweltbox/{tenant_id}/%topic%/%prefix%/`, `SetOption3 1` und `TelePeriod 300` enthalten.

#### Scenario: Topic und FullTopic

- **WHEN** die Config für Tenant `de-hh-gs-test` und Gerät `esp01` erzeugt wird
- **THEN** lauten die Einträge `Topic esp01` und `FullTopic umweltbox/de-hh-gs-test/%topic%/%prefix%/`

#### Scenario: Kompatibilität mit Broker und Node-RED

- **WHEN** das Gerät mit dieser Config Telemetrie sendet
- **THEN** liegt das Topic unter `umweltbox/{tenant}/{device}/tele/` im ACL-Schreibbereich und wird vom Abonnement `umweltbox/#` erfasst
