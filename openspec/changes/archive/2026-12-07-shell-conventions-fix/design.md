# Design

## Context

Aktueller Zustand: zahlreiche `.sh`-Skripte verstoßen gegen die im `shell`-Skill definierten Vorgaben; `shellcheck -x` meldet Findings. Die Vorgaben können sich ändern (Skill wird weiterentwickelt), daher dürfen Regeln nicht hart in Code oder Tests verdrahtet werden. Siehe `proposal.md` (Why).

## Goals / Non-Goals

**Goals:**
- Alle `.sh`-Skripte `shellcheck -x`-clean (bzw. begründete, line-lokale Disables).
- Einheitliche Header und `set -eu -o pipefail`.
- Dynamische Ableitung der Prüfkriterien aus dem `shell`-Skill (keine hart codierten Regeln).

**Non-Goals:**
- Keine Verhaltensänderung der Skripte.
- Keine neuen Skripte.
- Keine CI-Pipeline-Änderungen.

## Decisions

- **Dynamische Regeln statt hart codiert:** Die Konformitätsprüfung liest die Vorgaben aus dem `shell`-Skill (`.agents/.../shell/SKILL.md` bzw. `~/.config/.../shell/SKILL.md`) und wendet `shellcheck -x` an. Shellcheck selbst ist der stabile, maschinenlesbare Prüfer; skill-spezifische Strukturvorgaben (Header, Trap) werden per Review/Checkliste geprüft.
- **Quoting/Redirects:** Befunde werden direkt im Code behoben, nicht per Disable (außer dokumentierter Ausnahme).
- **Header-Wahl:** Alpine-Container-Skripte (`selfservice/entrypoint.sh`, `mosquitto-reload.sh`) nutzen BusyBox-Header; restliche Host-/Jenkins-Skripte Bash-Header.

## Risks / Trade-offs

- [Skill ändert sich] → Regeln werden bei jeder Prüfung neu aus dem Skill gelesen; kein hart codierter Regelsatz.
- [Übersehen von Skripten] → Vollständiger `find`-Lauf über `*.sh` (ohne vendor/node_modules/.venv).

## Migration Plan

1. `shellcheck -x` auf allen Skripten ausführen, Findings beheben.
2. Header/`set`/`trap`/`command -v` ergänzen, wo fehlend.
3. Executable-Bit in git prüfen/setzen (`git update-index --chmod=+x`).
4. Erneut `shellcheck -x` + `sh -n`/`bash -n` ausführen.

## Open Questions

- (keine)