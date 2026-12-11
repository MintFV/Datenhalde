# Tasks

## 1. Redirect und Header

- [x] 1.1 `$redirect_host`-Map in `nginx/conf.d/00-security-maps.conf` ergänzen (Verifikation: `nginx -t` erfolgreich).
- [x] 1.2 `01-http.conf`: Redirect auf `$redirect_host` umstellen (Verifikation: Anfrage mit fremdem `Host`-Header liefert keinen externen `Location`-Wert; Normalredirect bleibt 301 zu `https://`).
- [x] 1.3 `X-XSS-Protection` aus `02-ssl.conf` entfernen (Verifikation: `curl -I https://...` zeigt den Header nicht mehr).
- [x] 1.4 Playwright-Test für den Header auf Abwesenheit umstellen und Redirect-Test um fremden Host ergänzen (Verifikation: Suite `nginx` gegen mintfv vollständig grün).

## 2. Content-Security-Policy

- [x] 2.1 `$csp_policy`-Map mit strikter Default-Richtlinie und Ausnahmen für Grafana, Node-RED, Decap CMS und ggf. Selfservice anlegen (Verifikation: `nginx -t` erfolgreich).
- [x] 2.2 `02-ssl.conf`: CSP-Header aus der Map setzen, bisherige hartcodierte CSP entfernen (Verifikation: Startseite liefert CSP ohne `unsafe-inline`/`unsafe-eval`, Ausnahme-Locations liefern ihre erweiterte CSP).
- [x] 2.3 Web-Apps nach dem Reload im Browser/Playwright prüfen (Verifikation: Grafana, Node-RED, CMS und Selfservice laden ohne CSP-Fehler).

## 3. TLS und MQTT-Stream

- [x] 3.1 Keine `ssl_stapling`-Direktiven in `02-ssl.conf` (Let's Encrypt liefert seit 2025 keine OCSP-URL mehr) und CRL-Distribution-Point im Zertifikat nachweisen (Verifikation: `nginx -t` ohne Stapling-Warnung, `openssl x509 -text` zeigt `CRL Distribution Points`).
- [x] 3.2 `stream.d/mqtt.conf`: `error_log` auf `warn` und `ssl_handshake_timeout 10s` setzen (Verifikation: `nginx -t` erfolgreich, MQTTS-Verbindung weiterhin `Verify return code: 0`).

## 4. Verifikation und Deploy

- [x] 4.1 Alle Endpunkte und die Playwright-Suite `nginx` prüfen (Verifikation: `/`, `/selfservice/health`, `/grafana/api/health`, `/nodered/` ohne 502; Suite grün).
- [x] 4.2 Doku-Code-Abgleich um einen Nachtrag ergänzen (Verifikation: Datum, Maßnahmen und Verifikation dokumentiert).
