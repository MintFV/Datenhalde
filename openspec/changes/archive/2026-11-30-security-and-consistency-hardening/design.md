# Design

## Context

Die Änderungen betreffen mehrere Dateien über drei Bereiche: Node-RED-Konfiguration (`settings.js`), Selfservice-App (`entrypoint.sh`, `auth/routes.py`, `mqtt/routes.py`, `mqtt/service.py`, `requirements.txt`, `pyproject.toml`) und Dokumentation (`02`, `03`, `04`, `manage_mqtt_users.sh`). Keine neuen Abhängigkeiten, keine Datenmodell-Änderungen, keine Migrationen.

## Goals / Non-Goals

**Goals:**
- Hardcoded Secrets durch ENV-basierte Konfiguration ersetzen
- Deployment-Validierung für fehlende Secrets
- Open-Redirect-Schutz verschärfen
- Dokumentationsdrift beheben (`commands/` → `cmnd/`, `measurement: umweltbox` → `sensors`)
- Toten Code und ungenutzte Abhängigkeiten entfernen

**Non-Goals:**
- Keine neuen Features oder Endpunkte
- Keine Änderung an Spec-Level-Verhalten
- Keine Änderung an der Datenbank oder Migrationen
- Keine Änderung an der MQTT-ACL-Logik (nur Doku)

## Decisions

### 1. `credentialSecret` aus ENV lesen (fail-fast)

**Entscheidung:** `settings.js` liest `process.env.NODE_RED_CREDENTIAL_SECRET` und bricht beim Laden ab (`throw new Error`), wenn der Wert leer oder der Platzhalter aus `env.example` (`changeme_with_32byte_hex_string`) ist. Kein Fallback auf leeren String.

**Alternativen:**
- Fallback `|| ""` → verworfen, da Node-RED dann unverschlüsselte Credentials speichert (Generated secret leer = keine Verschlüsselung).
- Secret im Dockerfile als ARG setzen → verworfen, da Secrets nicht in Images gehören
- Secret in `settings.js` als Platzhalter lassen → verworfen, da das genau der aktuelle Fehler ist

**Rationale:** Die ENV-Var wird bereits in `docker-compose.yaml:491` übergeben, aber `settings.js` liest sie nie. Fail-fast (analog zur `SELFSERVICE_SECRET_KEY`-Validierung im EntryPoint) verhindert, dass Node-RED mit unverschlüsselten Credentials startet. Auf `mintfv` ist der Wert in `.env` identisch mit dem bisherigen hardcoded Wert (64 Hex-Zeichen, Präfix `16a97473`), daher bleibt `flows_cred.json` entschlüsselbar.

### 2. `SELFSERVICE_SECRET_KEY` Validation im Entrypoint

**Entscheidung:** Shell-Check in `entrypoint.sh` vor dem Start von gunicorn.

**Alternativen:**
- Validierung in `config.py` (Python) → verworfen, da der Container trotzdem startet und erst beim ersten Request fehlschlägt
- Validierung im Dockerfile → verworfen, da ENV-Var erst zur Laufzeit bekannt ist

**Rationale:** Frühes Scheitern (fail-fast) ist besser als stilles Weiterlaufen mit unsicherem Default.

### 3. Open-Redirect-Schutz

**Entscheidung:** Zusätzliche Prüfung `not next_page.startswith("//")`.

**Alternativen:**
- `urllib.parse` für URL-Validierung → verworfen, da Overkill für einen einfachen Redirect
- Whitelist-basierte Validierung → verworfen, da zu restriktiv

**Rationale:** Minimaler Fix, der `//evil.com` blockiert, ohne legitime relative Pfade zu brechen.

### 4. Totcode-Entfernung

**Entscheidung:** `passlib` aus `requirements.txt` und `pyproject.toml` entfernen. `_generate_password()` und `list_mqtt_users()` aus dem Code entfernen.

**Rationale:** Ungenutzter Code erhöht Wartungsaufwand und kann Sicherheitslücken einführen (z. B. veraltete `passlib`-Version).

### 5. Dokumentations-Korrekturen

**Entscheidung:** Nur Textänderungen in Markdown und Shell-Skripten. Keine Code-Änderungen an der ACL-Logik.

**Rationale:** Die Code-seitige ACL-Logik nutzt bereits `cmnd/` und `sensors`. Die Doku muss nur angepasst werden.

## Risks / Trade-offs

- **Node-RED `credentialSecret` leer:** Wenn `NODE_RED_CREDENTIAL_SECRET` fehlt oder der Platzhalter ist, verweigert `settings.js` das Laden (fail-fast). → Mitigation: Sicherstellen, dass `.env` einen echten 64-Hex-Wert enthält; auf `mintfv` ist das bereits der Fall und deckt sich mit dem Wert, mit dem `flows_cred.json` verschlüsselt wurde.
- **`passlib`-Entfernung:** Falls ein anderes Modul `passlib` importiert (aktuell nicht der Fall), bricht der Build. → Mitigation: `grep -r passlib` vor dem Entfernen.
- **Open-Redirect-Fix:** Bestehende Tests prüfen nur `startswith("/")`. Kein Test für `//host/...`. → Mitigation: Test hinzufügen.
- **Shell-Skript-Qualität:** `shellcheck` wird als Entwicklungs-Tool (Agent + Pre-Commit-Hook) eingesetzt, nicht als Runtime-Check in Containern. → Mitigation: Pre-Commit-Hook in `.githooks/` einrichten, Agent-Anweisung in `AGENTS.md` ergänzen.

## Migration Plan

1. Änderungen committen
2. CI (ruff, mypy, pytest) muss grün sein
3. Deploy auf Server (Selfservice-Image neu bauen, Node-RED neu starten)
4. Verifizieren: Node-RED startet mit ENV-based credentialSecret, Selfservice lehnt leeren Secret-Key ab

## Open Questions

- (keine)