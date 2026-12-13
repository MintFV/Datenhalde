# Spec Delta

## ADDED Requirements

### Requirement: Grafana-Bereiche sind nach Tenant getrennt

Jeder Tenant SHALL einen eigenen Grafana-Bereich erhalten, dessen Zugriff über Bereichsberechtigungen auf die Mitglieder dieses Tenants beschränkt ist. Ein Nutzer SHALL nur die Bereiche seiner berechtigten Tenants sehen.

#### Scenario: Fremder Tenant-Bereich

- **WHEN** ein Nutzer ohne Mitgliedschaft im Tenant dessen Grafana-Bereich aufruft
- **THEN** wird der Zugriff verweigert

#### Scenario: Mehrere Tenants

- **WHEN** ein Nutzer Mitglied in zwei Tenants ist
- **THEN** sieht er die Bereiche beider Tenants, aber keinen weiteren

### Requirement: Tenant-User erstellen eigene Dashboards

`tenant-admin` und `member` SHALL im eigenen Bereich Dashboards anlegen und bearbeiten dürfen. Die Quelle eines Dashboards SHALL fest verdrahtet sein und der Tenant-Filter SHALL nicht durch den Betrachter veränderbar sein.

#### Scenario: Dashboard im eigenen Bereich

- **WHEN** ein Tenant-Admin ein Dashboard erstellt
- **THEN** liegt es im Bereich seines Tenants und zeigt standardmäßig nur dessen Daten

#### Scenario: Manipulation des Filters

- **WHEN** ein Nutzer versucht, den fest eingebauten Tenant-Filter im Dashboard zu ändern
- **THEN** bietet die Oberfläche dafür keine Möglichkeit

### Requirement: Systemweite und Admin-Dashboards sind getrennt

Dashboards, die mehrere Tenants vergleichen, SHALL in einem separaten Bereich liegen, auf den nur der Plattform-Admin zugreifen kann. Tenant-User SHALL sie nicht sehen oder bearbeiten dürfen.

#### Scenario: Vergleich über Tenants

- **WHEN** der Plattform-Admin ein Vergleichs-Dashboard öffnet
- **THEN** kann er Daten mehrerer Tenants auswählen

#### Scenario: Tenant-User ohne Zugriff

- **WHEN** ein Tenant-User den Admin-Bereich aufruft
- **THEN** wird der Zugriff verweigert

### Requirement: Grafana greift nur lesend auf InfluxDB zu

Aus Grafana SHALL ausschließlich lesend auf InfluxDB zugegriffen werden. Dashboards SHALL keine Schreib-, Änderungs- oder Löschoperationen auslösen können.

#### Scenario: Nur Leseabfragen

- **WHEN** ein Dashboard eine Abfrage ausführt
- **THEN** ist es eine Leseabfrage (SQL `SELECT` bzw. InfluxQL-Lesen) und keine schreibende Anweisung

### Requirement: Der Zugang zu Grafana ist pro Nutzer oder pro Tenant möglich

Der Login SHALL pro Nutzer mit Zugriff auf berechtigte Bereiche angestrebt werden. Ist das in der ersten Phase nicht umsetzbar, SHALL ein geteilter Login pro Tenant genügen. Die technische Umsetzung SHALL für den Endnutzer transparent sein.

#### Scenario: Geteilter Login als Fallback

- **WHEN** der Pro-Nutzer-Login noch nicht verfügbar ist
- **THEN** erhält jeder Tenant einen eigenen Zugang und der Nutzer bemerkt bei der Anmeldung keinen Unterschied im Ablauf
