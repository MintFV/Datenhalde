# Tasks

## 1. Redirect und Header

- [ ] 1.1 `$redirect_host`-Map in `nginx/conf.d/00-security-maps.conf` ergänzen (Verifikation: `nginx -t` erfolgreich).
- [ ] 1.2 `01-http.conf`: Redirect auf `$redirect_host` umstellen (Verifikation: Anfrage mit fremdem `Host`-Header liefert keinen externen `Location`-Wert; Normalredirect bleibt 301 zu `https://`).
- [ ] 1.3 `X-XSS-Protection` aus `02-ssl.conf` entfernen (Verifikation: `curl -I https://...` zeigt den Header nicht mehr).
- [ ] 1.4 Playwright-Test für den Header auf Abwesenheit umstellen und Redirect-Test um fremden Host ergänzen (Verifikation: Suite `nginx` gegen mintfv vollständig grün).

## 2. Content-Security-Policy

- [ ] 2.1 `$csp_policy`-Map mit strikter Default-Richtlinie und Ausnahmen für Grafana, Node-RED, Decap CMS und ggf. Selfservice anlegen (Verifikation: `nginx -t` erfolgreich).
- [ ] 2.2 `02-ssl.conf`: CSP-Header aus der Map setzen, bisherige hartcodierte CSP entfernen (Verifikation: Startseite liefert CSP ohne `unsafe-inline`/`unsafe-eval`, Ausnahme-Locations liefern ihre erweiterte CSP).
- [ ] 2.3 Web-Apps nach dem Reload im Browser/Playwright prüfen (Verifikation: Grafana, Node-RED, CMS und Selfservice laden ohne CSP-Fehler).

## 3. TLS und MQTT-Stream

- [ ] 3.1 `ssl_stapling on` und `ssl_stapling_verify on` im HTTPS-Serverblock ergänzen (Verifikation: `openssl s_client -status` zeigt OCSP-Status `good`).
- [ ] 3.2 `stream.d/mqtt.conf`: `error_log` auf `warn` und `ssl_handshake_timeout 10s` setzen (Verifikation: `nginx -t` erfolgreich, MQTTS-Verbindung weiterhin `Verify return code: 0`).

## 4. Verifikation und Deploy

- [ ] 4.1 Alle Endpunkte und die Playwright-Suite `nginx` prüfen (Verifikation: `/`, `/selfservice/health`, `/grafana/api/health`, `/nodered/` ohne 502; Suite grün).
- [ ] 4.2 Doku-Code-Abgleich um einen Nachtrag ergänzen (Verifikation: Datum, Maßnahmen und Verifikation dokumentiert).
