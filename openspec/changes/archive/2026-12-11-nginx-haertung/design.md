# Design

## Context

`nginx.conf` lädt `00-*.conf` vor den Server-Blöcken; `add_header_inherit merge` ist global gesetzt. Die aktuelle CSP liegt im HTTPS-Serverblock und erlaubt `unsafe-inline`/`unsafe-eval` für alle Locations. Die Apps Grafana, Node-RED und Decap CMS benötigen teils Inline-Skripte. Der MQTT-Stream liegt in `stream.d/mqtt.conf` und protokolliert aktuell auf `debug`.

## Goals / Non-Goals

**Goals:**
- Kein offener Redirect über den `Host`-Header.
- Entfernung des veralteten X-XSS-Protection-Headers.
- Strikte CSP als Default, gezielte Ausnahmen pro Location.
- Keine wirkungslosen Stapling-Direktiven und ruhigere MQTT-Stream-Logs.

**Non-Goals:**
- Änderung der TLS-Versionen oder Cipher-Listen.
- Änderung der Rate-Limits oder Security-Maps.
- Einführung eines separaten CSP-Report-Endpoints.
- Neuausstellung des TLS-Zertifikats.

## Decisions

### Redirect-Ziel über Map

In `00-security-maps.conf` wird `$redirect_host` aus `$http_host` gemappt: erlaubte Namen (`mintfv.peddy.net`, `localhost`, `nginx`, `127.0.0.1`) werden auf sich selbst abgebildet, alles andere auf den konfigurierten Produktionshost. `01-http.conf` nutzt `https://$redirect_host$request_uri`.

**Alternative:** `$server_name` direkt – verworfen, weilTests und lokale Checks mit `nginx` als Host funktionieren sollen. **Alternative:** `$http_host` ungeprüft – ist der aktuelle Fehler.

### CSP über Map-Variable

Statt `add_header` pro Location wird `$csp_policy` in `00-security-maps.conf` aus `$uri` gemappt. Der Serverblock setzt `add_header Content-Security-Policy $csp_policy always;`. Die Default-Richtlinie ist ohne `unsafe-inline`/`unsafe-eval`; für `~^/grafana/`, `~^/nodered/`, `~^/cms/`, `/auth`, `/callback` und bei Bedarf `/selfservice/` werden die benötigten Quellen ergänzt. Damit bleibt `add_header_inherit merge` unschädlich, weil nur ein CSP-Header gesetzt wird.

### Header entfernen, Test anpassen

`add_header X-XSS-Protection ...` wird gelöscht. Der Playwright-Test „X-XSS-Protection set" wird durch einen Test auf **Abwesenheit** ersetzt.

### Kein OCSP-Stapling

Let's Encrypt entfernt seit dem 7.5.2025 OCSP-URLs aus Zertifikaten und hat die Responder am 6.8.2025 abgeschaltet; Revocation läuft über CRLs (`CRL Distribution Points`, hier `http://yr1.c.lencr.org/40.crl`). `ssl_stapling on` würde von nginx mit `no OCSP responder URL in the certificate` verworfen. Daher werden keine Stapling-Direktiven gesetzt.

**Alternative:** Direktiven behalten und die Warnung dokumentieren – verworfen, weil sie keine Funktion haben und im Log Rauschen erzeugen.

### MQTT-Stream

`error_log /dev/stderr warn;` und `ssl_handshake_timeout 10s;`. Die Zugriffslog-Formatierung bleibt unverändert.

## Risks / Trade-offs

- [CSP zu streng bricht Apps] → vor der Umsetzung die betroffenen Locations per Browser/Playwright prüfen und Ausnahmen nur dort ergänzen.
- [Veraltete OCSP-Erwartung in Tools/Monitoring] → CRL-Distribution-Point im Zertifikat als Nachweis dokumentieren; keine Stapling-Prüfung mehr durchführen.
- [Host-Map trifft Proxy-Ketten] → erlaubte lokale Namen bleiben erhalten; Produktion nutzt `mintfv.peddy.net`.
- [Teständerung] → bestehender Header-Test wird bewusst umgestellt, nicht entfernt.

## Migration Plan

Config auf mintfv ändern, `nginx -t` (ohne Stapling-Warnung), `docker compose kill -s HUP nginx`, Endpunkte und Playwright-Suite `nginx` prüfen, MQTT-TLS kontrollieren und den CRL-Distribution-Point im Zertifikat nachweisen. Bei Fehlern Config aus dem vorherigen Commit zurückspielen und erneut HUP.
