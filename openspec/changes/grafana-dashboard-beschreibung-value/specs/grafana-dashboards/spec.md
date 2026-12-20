# Spec Delta

## ADDED Requirements

### Requirement: Legendre von Zeitreihen sind lesbar

Die Legendre der Zeitreihen-Panels in provisionierten Dashboards SHALL keine
technischen Feldnamen wie `value` als Serienpräfix enthalten. Jede Serie SHALL
stattdessen die Geräte- oder Tenant-Bezeichnung und, sofern vorhanden, die
Einheit der Messgröße zeigen. Die Messwerte und die Auswahl der Tenants SHALL
dadurch unverändert bleiben.

#### Scenario: Legendeneinträge im Übersichts-Dashboard

- **WHEN** das Dashboard „mintfv - Umweltbox Übersicht" im Selfservice-iframe geöffnet wird
- **THEN** zeigen die Legendre der Panels für Temperatur, Luftfeuchte und Taupunkt Bezeichnungen wie „uwbox22" oder „de-hh-mintfv-uwbox01" und keine Einträge mit dem Präfix „value"

#### Scenario: Weitere provisionierte Dashboards

- **WHEN** ein weiteres provisioniertes Dashboard eine Zeitreihe mit dem Feldnamen `value` als Messspalte darstellt
- **THEN** ist der Legendeneintrag ohne das Präfix „value" lesbar und nennt die zugehörige Geräte- oder Tenant-Bezeichnung

#### Scenario: Datenfluss bleibt unverändert

- **WHEN** die Legendenbeschriftung korrigiert ist
- **THEN** liefern die Zeitreihen-Abfragen weiterhin dieselben Messpunkte aus `sensors` und die Template-Variable für Tenants bleibt gefüllt

### Requirement: Farben bleiben den Identitäten zugeordnet

Feste Farb-Overrides in provisionierten Dashboards SHALL auf die neuen
Seriennamen passen. Eine Geräte- oder Tenant-Identität SHALL über alle
Zeitreihen-Panels und die Wertetabelle hinweg dieselbe Farbe behalten. Alte
Identitäten SHALL ihre Farbe behalten, solange sie im Beobachtungsfenster
angezeigt werden.

#### Scenario: Farbe nach Legendenumstellung

- **WHEN** ein Zeitreihen-Panel Serien mit dem Präfix `°C` oder `%` anzeigt
- **THEN** trifft der Farb-Override auf die neue Identität zu und die Farbe entspricht der Identität in der Wertetabelle

#### Scenario: Alte und neue Identität gleichzeitig

- **WHEN** dieselbe Box im Beobachtungsfenster unter alter und neuer Identität angezeigt wird
- **THEN** verwenden beide Einträge dieselbe Farbe
