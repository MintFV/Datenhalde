# Design

## Context

Bootstrap 5.3.3 und Bootstrap Icons 1.11.3 liegen als Vendor-Dateien im Repository. Dependabot kann beliebige Vendor-Dateien nicht beobachten; es benötigt ein Manifest. Die vorhandene Dependabot-Konfiguration deckt bereits `pip`, `npm` für `/tests` und `github-actions` ab.

## Goals / Non-Goals

**Goals:**

- Wöchentliche Dependabot-PRs für Bootstrap und Icons.
- Vendor-Dateien und Manifest können nicht unbemerkt auseinanderlaufen.
- Der Sync ist lokal und in der CI mit einem Befehl reproduzierbar.

**Non-Goals:**

- Kein automatisches Mergen von Dependabot-PRs.
- Kein automatisches Zurückschreiben der Vendor-Dateien in den Dependabot-PR; der Sync wird nachgezogen, bevor der PR grün wird.
- Keine Änderung an der Bootstrap-Version in diesem Change.

## Decisions

**1. Mini-npm-Projekt als Manifest.** `selfservice/frontend/package.json` pinnt beide Pakete exakt; das Lockfile sichert die transitive Auflösung. Alternative: Versionen nur im Sync-Skript – verworfen, weil Dependabot sie dann nicht sieht.

**2. Sync statt manueller Kopie.** `sync-vendor.mjs` kopiert die fünf benötigten Dateien aus `node_modules`. Alternative: Vendor-Dateien direkt per `curl` von jsDelivr laden – verworfen, weil das keine Abhängigkeitsverwaltung und keine Prüfsumme über das Lockfile hätte.

**3. CI prüft den Diff.** Der Job `vendor-assets` führt `npm ci`, den Sync und `git diff --exit-code` aus. Ein Dependabot-PR, der nur Manifest und Lockfile ändert, wird rot, bis `npm run sync-vendor` ausgeführt und committet wurde. Alternative: Job nur warnen lassen – verworfen, weil dann veraltete Vendor-Dateien gemergt werden könnten.

**4. Kein automatischer Commit durch die CI.** Ein Rückschreiben mit dem Standard-`GITHUB_TOKEN` würde keinen neuen CI-Lauf auslösen und den PR mit veralteten Checks zurücklassen. Ein PAT wäre eine zusätzliche Secret-Abhängigkeit. Deshalb bleibt der letzte Sync-Schritt bewusst beim Entwickler bzw. Agenten.
