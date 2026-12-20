# Tasks

## 1. Bestandsaufnahme

- [x] 1.1 Alle Dateien unter `grafana/dashboards/` auf Zeitreihen mit dem Feldnamen `value` als Legendre prüfen und die betroffenen Panels auflisten; Verifikation: Liste der Dateien und Panel-Titel liegt vor.
- [x] 1.2 Titel, UID und die drei `rawSql`-Abfragen des Übersichts-Dashboards vor der Änderung festhalten; Verifikation: Ausgangswerte sind dokumentiert und mit der Grafana-Dashboard-Liste verglichen.

## 2. Dashboard-Anpassung

- [x] 2.1 Die drei Zeitreihen-Abfragen in `grafana/dashboards/mintfv-dashboard.json` so anpassen, dass die Messspalte einen lesbaren Namen mit Einheit (`°C` beziehungsweise `%`) liefert; Verifikation: `python -m json.tool grafana/dashboards/mintfv-dashboard.json` ist erfolgreich und der Diff enthält nur die drei `rawSql`-Felder.
- [x] 2.2 Falls der Alias die Legendre nicht bereinigt, in den betroffenen Panels den `renameByRegex`-Transform als Rückfall ergänzen; Verifikation: die Seriennamen im geöffneten Dashboard enthalten kein `value` mehr (Alias greift, kein Transform nötig).
- [x] 2.3 Weitere in 1.1 identifizierte Dashboard-Dateien analog anpassen; Verifikation: eine Suche über `grafana/dashboards/` findet keine verbleibende Zeitreihen-Abfrage mit `value` als Legendre.
- [x] 2.4 Kurzen Nachtrag in `docs/Projekt-Meta-Doku/10_Doku_Code_Abgleich_2026-11.md` schreiben; Verifikation: der Nachtrag nennt das Dashboard, den Grund und das Prüfergebnis.

## 3. Verifikation und Abnahme

- [x] 3.1 Die geänderten `rawSql`-Abfragen gegen InfluxDB 3 ausführen; Verifikation: Punktzahlen und Zeitfenster entsprechen den Werten vor der Änderung.
- [x] 3.2 Dashboard-Dateien auf mintfv einspielen und den Provisioning-Reload abwarten; Verifikation: die Grafana-API listet „mintfv - Umweltbox Übersicht" mit unveränderter UID.
- [x] 3.3 Das Dashboard im Selfservice-iframe öffnen und die drei Zeitreihen prüfen; Verifikation: Legendre zeigen Geräte- oder Tenant-Bezeichnung und Einheit ohne `value`, Messwerte sind vorhanden und die Tenant-Auswahl ist gefüllt (Playwright gegen das Public Dashboard: 10 `°C`-, 5 `%`-, 0 `value`-Legenden).
- [x] 3.4 Playwright-Suite `grafana` ausführen; Verifikation: `./tests/run-tests.sh grafana` endet ohne Fehler (7/7 Tests gegen die produktive URL).

## Workflow follow-up

- Nach Review und Abnahme den Change mit `openspec-archive-change` archivieren.
- Nach dem Archivieren das Ergebnis gegen die main specs verifizieren.
