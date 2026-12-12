# selfservice-accessibility Specification

## Purpose

Diese Capability beschreibt die Barrierefreiheit der Selfservice-Oberfläche. Maßstab ist WCAG 2.1 AA, mindestens jedoch ein ausreichender Farbkontrast und eine sichtbare Tastaturbedienung in hellem und dunklem Modus.

## Requirements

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

### Requirement: Nicht-Text-Kontrast und Fokusindikator

Bedienelemente, deren Grenzen oder Zustand für die Bedienung nötig sind, SHALL mindestens 3:1 zum angrenzenden Hintergrund erreichen. Jedes per Tastatur erreichbare Element SHALL einen sichtbaren Fokusindikator von mindestens 3:1 haben, der nicht nur über die Hintergrundfarbe wirkt.

#### Scenario: Tastaturfokus

- **WHEN** ein Link, eine Schaltfläche oder ein Formularelement per Tab fokussiert wird
- **THEN** ist ein deutlicher Fokusrahmen sichtbar, auch auf gefüllten grünen Flächen

#### Scenario: Schaltflächengrenze

- **WHEN** eine Primär- oder Outline-Schaltfläche neben dem Seitenhintergrund dargestellt wird
- **THEN** hebt sich ihre Grenze bzw. Fläche mit mindestens 3:1 ab

### Requirement: Struktur und Navigation sind zugänglich

Die Selfservice-Seiten SHALL die Sprache deklarieren (`lang="de"`), einen Hauptinhalt-Bereich (`main`) besitzen und einen Skip-Link anbieten, der den Hauptinhalt direkt fokussierbar macht.

#### Scenario: Skip-Link

- **WHEN** eine Seite geladen und der erste Tab-Fokus gesetzt wird
- **THEN** ist der Skip-Link sichtbar und springt beim Aktivieren zum Hauptinhalt

#### Scenario: Sprachdeklaration

- **WHEN** eine beliebige Selfservice-Seite ausgeliefert wird
- **THEN** enthält das `html`-Element `lang="de"` und die Seite genau einen `main`-Bereich

### Requirement: Bewegung respektiert die Systemeinstellung

Animationen und Übergänge SHALL bei `prefers-reduced-motion: reduce` deaktiviert oder auf ein Minimum reduziert werden.

#### Scenario: Reduzierte Bewegung

- **WHEN** das Betriebssystem reduzierte Bewegung anfordert
- **THEN** werden Übergänge und Hover-Animationen der Oberfläche nicht oder nur unmerklich ausgeführt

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
