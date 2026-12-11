# Proposal

## Why

Der HTTP-Server leitet mit `https://$host$request_uri` um und übernimmt damit einen beliebigen Host-Header (offener Redirect). Die globale CSP erlaubt `unsafe-inline`/`unsafe-eval` für alle Standorte, obwohl nur einzelne Web-Apps das brauchen. `X-XSS-Protection` ist veraltet, und der MQTT-Stream schreibt `error_log debug`. Zusätzlich wurde OCSP-Stapling konfiguriert, obwohl Let's-Encrypt-Zertifikate seit 2025 keine OCSP-URL mehr enthalten – nginx verwirft die Direktiven mit einer Warnung.

## What Changes

- **BREAKING (nur für Host-Header-Tests):** Der HTTP→HTTPS-Redirect verwendet nur noch den konfigurierten Zielhost; fremde Host-Header werden nicht übernommen.
- Veralteter `X-XSS-Protection`-Header wird entfernt; die Corresponding Playwright-Prüfung wird angepasst.
- CSP: strikte Basisrichtlinie ohne `unsafe-inline`/`unsafe-eval`; Ausnahmen nur in Locations, die sie tatsächlich brauchen (Grafana, Node-RED, Decap CMS, Selfservice).
- Keine `ssl_stapling`-Direktiven mehr: Let's Encrypt liefert Revocationdaten ausschließlich über CRLs; die wirkungslosen Direktiven und ihre Warnung werden entfernt.
- MQTT-Stream: `error_log` auf `warn` statt `debug`, `ssl_handshake_timeout` ergänzen.

## Capabilities

### New Capabilities

- `nginx-edge-security`: Erreichbarkeit über den Reverse Proxy, Header- und TLS-Richtlinien an der Edge inklusive MQTT-Stream.

### Modified Capabilities

<!-- Keine bestehenden Anforderungen ändern sich. -->

## Impact

- `nginx/conf.d/01-http.conf`, `nginx/conf.d/02-ssl.conf`, `nginx/stream.d/mqtt.conf`
- `tests/specs/nginx-security.spec.ts` (Header- und Redirect-Erwartungen)
- Verifikation auf mintfv: `nginx -t`, HTTPS-Endpunkte, MQTT-TLS, Playwright-Suite `nginx`, Beobachtung der Web-Apps auf Regex-/CSP-Fehler, CRL-Distribution-Point im Zertifikat.
