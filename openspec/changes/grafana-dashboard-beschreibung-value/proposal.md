# Proposal

## Why

Im eingebetteten Grafana-Dashboard „mintfv - Umweltbox Übersicht" zeigen die
Zeitreihen-Panels in der Legende Einträge wie „value uwbox22" oder
„value de-hh-mintfv-uwbox01". Der Feldname `value` aus der SQL-Abfrage wird von
Grafana als Teil der Serienbezeichnung übernommen und ist für die Nutzerinnen
und Nutzer des Selfservice-iframes nicht aussagekräftig. Die Messwerte selbst
sind korrekt; nur die Beschriftung ist unpassend.

## What Changes

- Die drei Zeitreihen-Abfragen (Temperatur, Luftfeuchte, Taupunkt) in
  `grafana/dashboards/mintfv-dashboard.json` SHALL die Messspalte mit einem
  verständlichen Namen liefern, sodass die Legende nur noch die Geräte- oder
  Tenant-Bezeichnung und gegebenenfalls die Einheit zeigt.
- Die übrigen provisionierten Dashboards SHALL auf dasselbe Muster geprüft
  werden; wo `value` ebenfalls in der Legende erscheint, SHALL die Beschriftung
  entsprechend korrigiert werden.
- Feste Farb-Overrides SHALL auf die neuen Seriennamen und die neuen Identitäten
  angepasst werden, damit eine Box über alle Panels und die Wertetabelle hinweg
  dieselbe Farbe behält.
- Die Anzahl der Messpunkte, die Filter und die Template-Variable für Tenants
  SHALL unverändert bleiben. Es gibt keine Änderung an InfluxDB-Daten,
  Abfrageergebnissen oder Grafana-Berechtigungen.

## Capabilities

### New Capabilities

Keine.

### Modified Capabilities

- `grafana-dashboards`: Die Capability SHALL zusätzlich regeln, dass Legendre
  von Zeitreihen-Panels lesbar sind und keine technischen Feldnamen wie
  `value` enthalten, und dass feste Farben einer Identität über alle Panels
  hinweg zugeordnet bleiben.

## Impact

- `grafana/dashboards/mintfv-dashboard.json`, `uwbox-temp-tau-feucht-c.json`
  (Farb-Overrides) und gegebenenfalls weitere Dashboard-Dateien unter
  `grafana/dashboards/`.
- Grafana-Provisioning und das iframe auf `mintfv.peddy.net`.
- Keine Auswirkung auf InfluxDB, MQTT, Selfservice oder bestehende Daten.
