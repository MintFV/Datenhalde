# Design

## Context

Siehe `proposal.md` für die Motivation. Ist-Stand (verifiziert gegen `selfservice/app/static/css/style.css`, `selfservice/app/templates/base.html` und Messungen der Kontrastverhältnisse):

- Die Palette definiert Text- und Flächenfarben in denselben Tokens (`--mintfv-green`). Im hellen Modus ist `#1b5e20` auf Weiß mit 7,87:1 gut, im dunklen Modus wird dasselbe Token aber zu `#4caf50`, das mit weißem Text nur 2,78:1 erreicht (Buttons, Navbar, Badges).
- `--mintfv-green-light` (`#43a047`) erreicht auf Weiß nur 3,30:1 und wird als Tabellenkopf-Rahmen und im Dark Mode als Textfarbe verwendet.
- `.text-muted` von Bootstrap (`#6c757d`) erreicht auf dem Seitenhintergrund `#e9ecef` nur 3,95:1.
- Das Tasmota-Panel nutzt `#1fa3ec` mit fast weißem Text (2,77:1).
- Es gibt keinen `:focus-visible`-Stil, keinen Skip-Link und keine Rücksicht auf `prefers-reduced-motion`.
- `base.html` deklariert bereits `lang="de"` und besitzt ein `main`-Element.

## Goals / Non-Goals

**Goals:**

- Alle Textkombinationen in hellem und dunklem Modus erreichen mindestens 4,5:1.
- Füllflächen und Fokusring erreichen mindestens 3:1.
- Tastaturbedienung wird durch Fokusring und Skip-Link verbessert.
- Ein Test verhindert unbemerkte Rückfälle.

**Non-Goals:**

- Keine vollständige WCAG-Auditierung aller Formulare und Tabellen; die Capability verankert den Rahmen und die Farbgebung, weitere Kriterien können später folgen.
- Keine Änderung an Bootstrap-Version, CDN-Einbindung oder Layout-Grundstruktur.
- Kein automatischer Dark-Mode-Umschalter; die Systemeinstellung bleibt maßgeblich.

## Decisions

**1. Aktion und Akzent trennen.** Neue Tokens `--mintfv-action`, `--mintfv-action-hover` und `--mintfv-focus` beschreiben gefüllte Flächen und Fokus. `--mintfv-green` bleibt der Text-Akzent. Im hellen Modus sind Aktion und Akzent identisch (`#1b5e20`), im dunklen Modus wird der Akzent hell (`#81c784`) und die Aktion dunkel (`#2e7d32`, weißer Text 5,13:1). Alternative: nur den dunklen Akzent abdunkeln – verworfen, weil dann Links und Icons auf dunklem Grund zu wenig Kontrast hätten.

**2. Kontraste werden gegen die tatsächlichen Hintergründe geprüft.** Der Test liest die CSS-Tokens aus `:root` und dem Dark-Mode-Block und prüft benannte Paare (Text/Hintergrund, Text/Karte, Weiß/Aktion, Akzent/Akzentfläche, Fokus/Hintergrund). Alternative: einen Browser-basierten Axe-Scan einführen – verworfen, weil dafür Playwright und ein laufender Stack nötig wären, während der Token-Test in der bestehenden Pytest-Suite ohne Abhängigkeiten läuft.

**3. Strukturtest über den Flask-Testclient.** Ein Test ruft die Startseite ab und prüft `lang="de"`, genau ein `main`-Element und den Skip-Link. Damit wird die Struktur unabhängig von der CSS-Datei abgesichert.

**4. Fokus nicht nur über Farbe.** `:focus-visible` erhält einen 3 px starken Rahmen mit `outline-offset`, zusätzlich bleibt Bootstraps Box-Shadow erhalten. Damit ist der Fokus auch bei Farbfehlsichtigkeit durch Form erkennbar.
