# Design

## Context

Die Maßnahmen sind bereits in `docker-compose.yaml`, `mosquitto.conf`, der Selfservice-Konfiguration, den CI-Workflows und `BACKUP.md` vorhanden. Sie wurden vor der Wiedereinführung des OpenSpec-Workflows umgesetzt und sind daher in keiner Spec erfasst. Ziel ist die nachträgliche Beschreibung des Ist-Standes.

## Goals / Non-Goals

**Goals:**
- Specs SHALL dem tatsächlichen Verhalten des Stacks entsprechen.
- Bestehende Umsetzungen SHALL unverändert bleiben.
- Jede neue Anforderung SHALL durch eine Verifikation gegen die vorhandene Konfiguration belegt werden.

**Non-Goals:**
- Neue Härtungsmaßnahmen oder Code-Änderungen.
- Änderung an Produktionssystemen.
- Umstellung bestehender Capabilities beyond `ci-quality-gates`.

## Decisions

### Retrospektive Specs statt Code-Änderung

Die Delta-Specs enthalten `ADDED`-Requirements für Verhalten, das bereits existiert. Der Apply-Schritt besteht ausschließlich aus Nachweisen; es gibt keine Implementierungsaufgaben.

**Alternative:** Main-Specs direkt bearbeiten – verworfen, weil der OpenSpec-Change die Änderung nachvollziehbar macht und die Verifikation als Tasks festhält.

### Capabilities nach Verhalten, nicht nach Dateien

Die neuen Capabilities beschreiben dauerhafte Systemeigenschaften (`container-runtime-hardening`, `transport-session-hardening`, `backup-protection`), nicht die einzelnen Commits oder Dateien.

### Bestehende Capability ergänzen

`ci-quality-gates` erhält `ADDED`-Requirements; bestehende Unit-Test-Anforderungen bleiben unverändert.

## Risks / Trade-offs

- [Spec beschreibt Code, der später geändert wird] → Verifikation im Apply-Schritt festhalten; künftige Änderungen laufen über neue Changes.
- [Doku-Nachtrag doppelt bestehende Inhalte] → nur kurzen Nachtrag mit Verweis auf die Specs ergänzen.

## Migration Plan

Keine Migration. Nach dem Apply: Verifikation, Doku-Nachtrag, Archivierung der Specs.
