# transport-session-hardening Specification

## Purpose

Beschreibt den Schutz von Transportverbindungen und Session-Daten für SMTP, MQTT und das Selfservice-Portal.

## Requirements

### Requirement: SMTP-Smarthost-Zertifikat wird geprüft

Das SMTP-Relay SHALL die Zertifikatsprüfung für den externen Smarthost aktivieren.

#### Scenario: Compose-Konfiguration

- **WHEN** `docker compose config` ausgewertet wird
- **THEN** ist `TLS_VERIFY` auf `yes` gesetzt

#### Scenario: Zustellung

- **WHEN** eine Testmail über den Smarthost versendet wird
- **THEN** zeigt das Exim-Log `CV=yes` und `TLS1.3`

### Requirement: MQTT-Broker begrenzt Ressourcen pro Verbindung

Mosquitto SHALL die maximale Paketgröße und die Anzahl gleichzeitiger Verbindungen begrenzen.

#### Scenario: Broker-Konfiguration

- **WHEN** `mosquitto.conf` geprüft wird
- **THEN** sind `max_packet_size 1048576` und `max_connections 100` gesetzt

### Requirement: Selfservice vertraut nur dem ersten Proxy

Der Selfservice SHALL genau einen vertrauenswürdigen Proxy-Hop auswerten und SHALL Session-Cookies mit `Secure`, `HttpOnly` und `SameSite=Lax` setzen.

#### Scenario: Anwendungskonfiguration

- **WHEN** die App-Konfiguration geprüft wird
- **THEN** ist `ProxyFix(x_for=1, x_proto=1)` aktiv und `SESSION_COOKIE_SECURE`, `SESSION_COOKIE_HTTPONLY` sowie `SESSION_COOKIE_SAMESITE` sind gesetzt

#### Scenario: Zugriffsprotokoll

- **WHEN** eine Anfrage über nginx eintrifft
- **THEN** protokolliert Gunicorn die Client-IP statt der nginx-IP
