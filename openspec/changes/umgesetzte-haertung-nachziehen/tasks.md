# Tasks

## 1. Container-Rechte verifizieren

- [x] 1.1 `docker-compose.yaml` auf `mcp-grafana`, `decap-cms` und Grafana-Provisioning prüfen (Verifikation: Security-Anchor, `read_only`, tmpfs, Limits, `user: 1000:1000`, Provisioning `:ro` vorhanden).
- [x] 1.2 Auf mintfv `docker compose exec decap-cms id` ausführen (Verifikation: `uid=1000(node)`).

## 2. Transport und Session verifizieren

- [x] 2.1 `TLS_VERIFY: "yes"` und die Mosquitto-Limits prüfen (Verifikation: Werte in `docker-compose.yaml` und `mosquitto.conf` stimmen mit den Specs überein).
- [x] 2.2 ProxyFix und Cookie-Flags prüfen (Verifikation: `ProxyFix(x_for=1, x_proto=1)`, `SESSION_COOKIE_SECURE`, `SESSION_COOKIE_HTTPONLY`, `SESSION_COOKIE_SAMESITE=Lax`).

## 3. CI und Backup verifizieren

- [x] 3.1 Alle Workflow-Dateien auf `permissions: contents: read` prüfen (Verifikation: `ci.yml`, `e2e.yml`, `mqtt-smoke.yml` enthalten den Block).
- [x] 3.2 Scan-Job prüfen (Verifikation: `pip-audit`, beide `npm audit`, Trivy mit SHA-Pin vorhanden; letzter CI-Lauf grün).
- [x] 3.3 `BACKUP.md` prüfen (Verifikation: Abschnitt „Backup Security" enthält Verschlüsselung und Zugriffsregeln).

## 4. Abschluss

- [x] 4.1 Doku-Code-Abgleich um einen Nachtrag ergänzen (Verifikation: Datum, Liste der nachgezogenen Maßnahmen und Spec-Verweis).
- [x] 4.2 `openspec validate umgesetzte-haertung-nachziehen --strict` ausführen (Verifikation: keine Fehler).
