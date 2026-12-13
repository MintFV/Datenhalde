# Spec Delta

## Purpose

Beschreibt die Einwilligung zur grundsätzlichen Veröffentlichung von Messdaten, die kuratierten öffentlichen Dashboards und den späteren Datenexport.

## ADDED Requirements

### Requirement: Bei der User-Anlage wird Open-Data-Einwilligung abgefragt

Die Registrierung SHALL vor dem Abschluss eine verständliche Erklärung enthalten, dass Daten gesammelt und grundsätzlich allen zur Verfügung gestellt werden. Die Einwilligung SHALL per Bestätigung erfolgen und mit Zeitpunkt und Textversion gespeichert werden. Ohne Einwilligung SHALL keine Registrierung möglich sein.

#### Scenario: Einwilligung erteilt

- **WHEN** ein User die Erklärung bestätigt
- **THEN** wird Zeitpunkt und Version der Einwilligung am User gespeichert

#### Scenario: Einwilligung fehlt

- **WHEN** ein User die Bestätigung nicht setzt
- **THEN** wird die Registrierung nicht abgeschlossen

### Requirement: Bei der Geräteregistrierung wird Open-Data-Einwilligung bestätigt

Das Anlegen eines Geräts SHALL eine Bestätigung verlangen, dass die erhobenen Daten grundsätzlich veröffentlicht und bereitgestellt werden können. Die Bestätigung SHALL mit Zeitpunkt und Textversion am Gerät gespeichert werden.

#### Scenario: Gerät ohne Bestätigung

- **WHEN** ein User ein Gerät anlegt, ohne die Bestätigung zu setzen
- **THEN** wird das Gerät nicht angelegt

### Requirement: Sichtbarkeit wird über kuratierte Dashboards gesteuert

Es SHALL keinen technischen `public`-Schalter pro Gerät geben. Öffentlich sichtbare Daten SHALL über öffentliche Dashboards dargestellt werden, die vom System vorgegeben und nicht von Tenant-Usern erstellt werden. Berechtigungen SHALL den Zugriff vereinfachen, nicht den Grundsatz der Offenheit ersetzen.

#### Scenario: Öffentliches Dashboard

- **WHEN** ein öffentliches Dashboard aufgerufen wird
- **THEN** zeigt es ausschließlich lesend gefilterte Gerätedaten und bietet keine Schreibrechte

#### Scenario: Tenant erstellt kein öffentliches Dashboard

- **WHEN** ein Tenant-User ein Dashboard erstellt
- **THEN** liegt es in seinem Bereich und wird nicht automatisch öffentlich

### Requirement: Öffentliche Dashboards sind über einen öffentlichen Link erreichbar

Öffentliche Dashboards SHALL ohne Tenant-Login über einen öffentlichen Link erreichbar sein. Die Filterung nach Tenant, Gerät, Sensor und Zeitraum SHALL auf die dafür freigegebenen Daten begrenzt sein.

#### Scenario: Aufruf ohne Anmeldung

- **WHEN** der öffentliche Link ohne Anmeldung geöffnet wird
- **THEN** wird das Dashboard angezeigt und alle anderen Bereiche bleiben unzugänglich

### Requirement: Der Datenexport ist ein späteres Thema

Der Download von Zeitreihen oder Ausschnitten, gegebenenfalls über eine MCP-Schnittstelle, SHALL in dieser Ausbaustufe nicht umgesetzt, aber im Design als Zielbild vermerkt werden.

#### Scenario: Export noch nicht verfügbar

- **WHEN** ein User in dieser Ausbaustufe seine Daten herunterladen möchte
- **THEN** verweist das System auf die spätere Bereitstellung des Exports
