# Spec Delta

## ADDED Requirements

### Requirement: Wegwerf-E-Mail-Domains werden abgelehnt

Die Registrierung SHALL E-Mail-Adressen von Wegwerf-Anbietern ablehnen. Die Prüfung SHALL die Domain und ihre Subdomains gegen eine gepflegte Liste vergleichen und eine verständliche Fehlermeldung ausgeben.

#### Scenario: Registrierung mit Wegwerf-Adresse

- **WHEN** sich ein User mit einer Domain aus der Liste registriert
- **THEN** wird die Registrierung abgelehnt

#### Scenario: Subdomain eines Wegwerf-Anbieters

- **WHEN** die Domain eine Subdomain eines gelisteten Anbieters ist
- **THEN** wird sie ebenfalls abgelehnt

#### Scenario: Normale Adresse

- **WHEN** die Domain nicht in der Liste steht
- **THEN** wird die Registrierung nicht wegen der Domain abgelehnt

### Requirement: Die Wegwerf-Liste ist versioniert und mit Metadaten gepflegt

Die Liste SHALL als eigene Datei im Repo in einem strukturierten Format (YAML oder JSON) vorliegen. Jeder Eintrag SHALL mindestens Domain, Aufnahmedatum, Aktualisierungsdatum und Quelle enthalten. Die Liste SHALL in dokumentierten Abständen neu recherchiert werden.

#### Scenario: Eintrag prüfen

- **WHEN** ein Eintrag der Liste gelesen wird
- **THEN** enthält er Domain, Zeitpunkte und Herkunftsangabe

#### Scenario: Neuer Anbieter

- **WHEN** ein neuer Wegwerf-Anbieter recherchiert wurde
- **THEN** wird er mit Metadaten ergänzt, ohne bestehende Einträge zu verändern
