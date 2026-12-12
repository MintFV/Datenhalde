# Proposal

## Why

Das Tasmota-Panel im Selfservice bildet die Weboberfläche der Geräte unter `http://uwbox23.local/mq?` eins zu eins nach. Die im vorherigen Barrierefreiheits-Change abgedunkelten Schaltflächenfarben weichen von der Geräteoberfläche ab und verfälschen diese Nachbildung. Die Originalfarben müssen erhalten bleiben.

## What Changes

- Tasmota-Panel-Farben (`--c_btn`, `--c_btnhvr`, `--c_btnsv`, `--c_btnsvhvr`) werden auf die Originalwerte zurückgesetzt.
- Die Kontrastanforderung der Capability `selfservice-accessibility` erhält eine dokumentierte Ausnahme für dieses nachgebildete Geräte-UI.
- Der Kontrasttest prüft für das Tasmota-Panel statt WCAG-Kontrast die exakten Originalfarben, damit die 1:1-Nachbildung nicht unbemerkt verändert wird.

## Capabilities

### Modified Capabilities

- `selfservice-accessibility`: Ausnahme für das Tasmota-Panel und Absicherung der Originalfarben.

## Impact

Nur `selfservice/app/static/css/style.css`, `selfservice/tests/test_accessibility.py` und die OpenSpec-Artefakte. Keine Änderung an Layout, Verhalten oder Sicherheit.
