# nginx-edge-security Specification

## Purpose

Beschreibt die Richtlinien des nginx-Reverse-Proxy an der Edge: erlaubte Weiterleitungen, Security-Header, TLS-Verifikation und das Logging des MQTT-Streams.

## Requirements

### Requirement: HTTPS-Redirect übernimmt keinen fremden Host

Der HTTP-Server SHALL Anfragen nur auf den konfigurierten Zielhost weiterleiten. Ein vom Client gesendeter `Host`-Header SHALL die Weiterleitung nicht auf einen anderen Host umlenken.

#### Scenario: Fremder Host-Header

- **WHEN** eine HTTP-Anfrage mit `Host: evil.example` an Port 8080 gestellt wird
- **THEN** zeigt der `Location`-Header der 301-Antwort nicht `evil.example`

#### Scenario: Normale Weiterleitung

- **WHEN** eine HTTP-Anfrage an Port 8080 gestellt wird
- **THEN** antwortet der Server mit 301 und einem `https://`-Location-Header

### Requirement: Kein veralteter X-XSS-Protection-Header

nginx SHALL den Header `X-XSS-Protection` nicht mehr senden.

#### Scenario: Security-Header-Prüfung

- **WHEN** die Startseite über HTTPS abgefragt wird
- **THEN** enthält die Antwort keinen `X-XSS-Protection`-Header

### Requirement: Content-Security-Policy ist standortspezifisch

Die CSP SHALL ohne `unsafe-inline` und `unsafe-eval` als Richtlinie für normale Standorte gelten. `unsafe-inline`/`unsafe-eval` SHALL nur in Locations gesetzt werden, in denen die jeweilige Web-App sie benötigt.

#### Scenario: Strikte Richtlinie auf der Startseite

- **WHEN** die Startseite über HTTPS abgefragt wird
- **THEN** enthält `Content-Security-Policy` `default-src 'self'` und weder `unsafe-inline` noch `unsafe-eval`

#### Scenario: Ausnahmen für Web-Apps

- **WHEN** Grafana, Node-RED oder Decap CMS über ihre Locations geladen werden
- **THEN** funktionieren die Oberflächen weiterhin und liefern keine CSP-Fehler, die das Laden blockieren

### Requirement: Keine wirkungslosen OCSP-Stapling-Direktiven

Der HTTPS-Server SHALL keine `ssl_stapling`-Direktiven setzen, solange das Let's-Encrypt-Zertifikat keine OCSP-Responder-URL enthält. Revocationinformationen SHALL stattdessen über den im Zertifikat enthaltenen CRL-Distribution-Point bereitgestellt werden.

#### Scenario: Zertifikat ohne OCSP-URL

- **WHEN** die nginx-Konfiguration geprüft und das Zertifikat inspiziert wird
- **THEN** enthält `02-ssl.conf` keine `ssl_stapling`-Direktiven, `nginx -t` ist ohne Stapling-Warnung erfolgreich und das Zertifikat enthält einen `CRL Distribution Points`-Eintrag

### Requirement: MQTT-Stream protokolliert nicht auf Debug-Ebene

Der MQTT-Stream-Block SHALL `error_log` mindestens auf `warn` setzen und SHALL ein `ssl_handshake_timeout` definieren.

#### Scenario: Stream-Konfiguration

- **WHEN** `nginx -t` ausgeführt und eine MQTTS-Verbindung aufgebaut wird
- **THEN** ist die Konfiguration gültig, die Verbindung erfolgreich und der Stream-Log enthält keine Debug-Ausgaben
