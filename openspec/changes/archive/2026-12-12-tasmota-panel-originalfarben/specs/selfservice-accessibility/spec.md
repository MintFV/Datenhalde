# Spec Delta

## Purpose

Präzisiert die Barrierefreiheits-Anforderungen für die Nachbildung der Tasmota-Geräteoberfläche im Selfservice.

## MODIFIED Requirements

### Requirement: Textkontrast erfüllt WCAG 2.1 AA

Text SHALL in hellem und dunklem Modus einen Kontrast von mindestens 4,5:1 zum Hintergrund haben; große Texte (ab 24 px bzw. 18,66 px fett) mindestens 3:1. Das gilt auch für sekundären Text, Tabellenköpfe, Code, Badges und Schaltflächenbeschriftungen. Ausgenommen ist das Tasmota-Panel, das die Geräteoberfläche unter `http://uwbox23.local/mq?` eins zu eins nachbildet: seine Farben SHALL exakt den Originalwerten entsprechen.

#### Scenario: Heller Modus

- **WHEN** Text im hellen Modus auf dem Seitenhintergrund, auf Karten oder auf einer gefüllten Schaltfläche dargestellt wird
- **THEN** erreicht jedes Text/Hintergrund-Paar mindestens 4,5:1

#### Scenario: Dunkler Modus

- **WHEN** das Betriebssystem den dunklen Modus anfordert und Text auf Hintergrund, Karte oder gefüllter Schaltfläche dargestellt wird
- **THEN** erreicht jedes Text/Hintergrund-Paar mindestens 4,5:1

#### Scenario: Tasmota-Panel behält Originalfarben

- **WHEN** das Tasmota-Panel im Selfservice dargestellt wird
- **THEN** entsprechen seine Farbtokens den Originalwerten der Geräteoberfläche und werden nicht an Kontrastanforderungen angepasst

### Requirement: Kontrast und Grundstruktur sind automatisiert geprüft

Die Kontrastpaare der zentralen CSS-Tokens SHALL für hellen und dunklen Modus automatisiert geprüft werden. Das Tasmota-Panel SHALL stattdessen auf seine exakten Originalfarben geprüft werden. Die Seitenstruktur (Sprachdeklaration, Skip-Link, `main`) SHALL ebenfalls automatisiert geprüft werden, damit eine spätere Änderung die Anforderungen nicht unbemerkt verletzt.

#### Scenario: Rückfall auf zu niedrigen Kontrast

- **WHEN** ein Token so geändert wird, dass ein geprüftes Paar unter 4,5:1 fällt
- **THEN** schlägt der Testlauf fehl und nennt das betroffene Paar

#### Scenario: Abweichende Tasmota-Farbe

- **WHEN** ein Farbtoken des Tasmota-Panels von der Geräteoberfläche abweicht
- **THEN** schlägt der Testlauf fehl und nennt das betroffene Token

#### Scenario: Entfernte Struktur

- **WHEN** Skip-Link, `lang="de"` oder der `main`-Bereich aus dem Layout entfernt wird
- **THEN** schlägt der Testlauf fehl
