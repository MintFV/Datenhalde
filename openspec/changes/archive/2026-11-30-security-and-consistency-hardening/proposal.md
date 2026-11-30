# Proposal

## Why

Nach der Bereinigung von `zz_xx.txt` aus der Git-History (Commit `eae7d51`) bleiben mehrere Sicherheits- und Konsistenzlücken bestehen: Ein hardcoded `credentialSecret` in `settings.js`, ein unsicherer Default für `SELFSERVICE_SECRET_KEY`, veraltete Dokumentationsreferenzen (`commands/` statt `cmnd/`, `measurement: umweltbox` statt `sensors`), toter Code (`passlib`, `_generate_password`, `list_mqtt_users`) und ein unvollständiger Open-Redirect-Schutz. Diese Lücken sollten geschlossen werden, bevor der nächste Feature-Entwicklungszyklus beginnt.

## What Changes

- **Sicherheit:** `credentialSecret` in `nodered/data/settings.js` aus Umgebungsvariable lesen statt hardcoded (fail-fast bei leerem Wert oder Platzhalter). `SELFSERVICE_SECRET_KEY`-Validierung in `entrypoint.sh` (Abbruch bei Default-Wert). Open-Redirect-Schutz in `auth/routes.py` verschärfen (`//host/...` blockieren).
- **Dokumentations-Konsistenz:** `commands/` → `cmnd/` in `02_Architektur_Uebersicht.md`, `03_MQTT_Topic_Struktur.md` und `manage_mqtt_users.sh`. `measurement: umweltbox` → `sensors` in `04_InfluxDB_Schema.md`. InfluxDB v2 Buckets → `mintfv`/`sensors` in `02`. Status-Banner in `03`. `nodered`-Rolle, `topic_for()`, Fail-Closed in `03` dokumentieren.
- **Code-Bereinigung:** Ungenutzte Abhängigkeit `passlib` und Funktionen `_generate_password()`, `list_mqtt_users()` entfernen.
- **Dokumentations-Korrektur:** `04`-Felder (`lat`/`lon`/`unit`/`altitude`) als "nicht implementiert" markieren.

## Capabilities

### New Capabilities

- (keine – reine Sicherheits- und Konsistenzhärtung)

### Modified Capabilities

- (keine – keine Änderung an Spec-Level-Verhalten)

## Impact

- **Code:** `nodered/data/settings.js`, `selfservice/entrypoint.sh`, `selfservice/app/auth/routes.py`, `selfservice/app/mqtt/routes.py`, `selfservice/app/mqtt/service.py`, `selfservice/requirements.txt`, `selfservice/pyproject.toml`
- **Doku:** `docs/Projekt-Meta-Doku/02_Architektur_Uebersicht.md`, `03_MQTT_Topic_Struktur.md`, `04_InfluxDB_Schema.md`, `manage_mqtt_users.sh`
- **Abhängigkeiten:** `passlib` aus `requirements.txt` und `pyproject.toml` entfernt
- **Breaking Changes:** Keine
- **Specs:** `skip_specs: true` (keine Spec-Level-Verhaltensänderung)