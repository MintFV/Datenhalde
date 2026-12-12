# Proposal

## Why

Die Farbgebung des Selfservice-Portals ist nicht durchgängig kontrastreich. Messungen der aktuellen Palette ergeben mehrere Verstöße gegen WCAG 2.1 AA: Im Dark Mode haben weiße Texte auf dem helleren Grün (`#4caf50`) nur 2,78:1, `.text-muted` auf dem Seitenhintergrund im hellen Modus 3,95:1 und die Tasmota-Schaltflächen 2,77:1. Zusätzlich fehlen ein sichtbarer Tastaturfokus, ein Skip-Link und eine dauerhafte Prüfung, die einen Rückfall verhindert. Barrierefreiheit ist derzeit nirgends als Anforderung verankert.

## What Changes

- Neue Capability `selfservice-accessibility` mit Anforderungen an Kontrast, Fokus, Struktur und reduzierte Bewegung.
- Farbtokens für hellen und dunklen Modus werden kontrastsicher gemacht; gefüllte Aktionen (Buttons, Navbar, Badges) erhalten eigene Tokens statt des Text-Akzents.
- `.text-muted`, Tasmota-Panel, Tabellenkopf, Auth-Kartenrahmen und dekorative Icons werden angepasst.
- Sichtbarer `:focus-visible`-Indikator, Skip-Link zum Hauptinhalt und `prefers-reduced-motion` ergänzen die Struktur.
- Ein automatisierter Test prüft die Kontrastpaare der CSS-Tokens in beiden Modi und die grundlegende Seitenstruktur, damit die Anforderung dauerhaft abgesichert ist.

## Capabilities

### New Capabilities

- `selfservice-accessibility`: Wahrnehmbarkeit, Bedienbarkeit und Struktur der Selfservice-Oberfläche nach WCAG 2.1 AA.

### Modified Capabilities

Keine.

## Impact

Betroffen sind `selfservice/app/static/css/style.css`, `selfservice/app/templates/base.html`, ein einzelnes dekoratives Icon-Template sowie neue Tests unter `selfservice/tests/`. Keine Änderung an Routen, Datenbank, Container-Konfiguration oder Sicherheitsmerkmalen.
