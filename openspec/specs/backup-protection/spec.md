# backup-protection Specification

## Purpose

Beschreibt, wie sensible Daten bei der Sicherung geschützt werden.

## Requirements

### Requirement: Backup-Dokumentation verlangt Verschlüsselung

Die Backup-Dokumentation SHALL für Zertifikate und andere sensible Daten eine Verschlüsselung vor dem Transfer vorgeben und SHALL den Zugriff auf SSH-Schlüssel und einen eingeschränkten Backup-Benutzer beschränken.

#### Scenario: Dokumentationsinhalt

- **WHEN** `BACKUP.md` geprüft wird
- **THEN** enthält der Abschnitt „Backup Security" ein Verschlüsselungsbeispiel mit `openssl enc` sowie Regeln für SSH-Keys und Backup-Benutzer
