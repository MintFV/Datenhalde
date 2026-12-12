# Design

## Context

Das Tasmota-Panel ist keine eigenständig gestaltete MintFV-Oberfläche, sondern eine Nachbildung der Geräte-Weboberfläche (`http://uwbox23.local/mq?`). Die Farben `#1fa3ec`, `#0e70a4`, `#47c266` und `#5aaf6f` stammen aus dem Tasmota-Theme und erreichen mit der fast weißen Beschriftung keine 4,5:1. Eine Anpassung würde die Nachbildung sichtbar verfälschen.

## Goals / Non-Goals

**Goals:**

- Die Tasmota-Farben bleiben exakt erhalten.
- Die Ausnahme ist in der Spec begründet und wird automatisiert auf exakte Farbwerte geprüft.
- Alle übrigen Selfservice-Komponenten behalten die WCAG-AA-Prüfung.

**Non-Goals:**

- Keine Änderung an der Tasmota-Geräteoberfläche selbst.
- Keine Aufgabe der Kontrastanforderungen für den Rest der Selfservice-Oberfläche.

## Decisions

**1. Ausnahme statt stiller Entfernung.** Die Kontrastanforderung nennt das Tasmota-Panel ausdrücklich als Ausnahme, weil es ein fremdes UI nachbildet. Alternative: Panel aus dem Test entfernen – verworfen, weil dann auch die Originalfarben unbemerkt geändert werden könnten.

**2. Regressionstest auf exakte Farbwerte.** Der Test vergleicht die fünf Panel-Tokens mit den erwarteten Originalwerten. Alternative: nur die Kontrastprüfung löschen – verworfen, weil die 1:1-Nachbildung dann nicht abgesichert wäre.
