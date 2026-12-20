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

## 4. Farbzuordnung

- [x] 4.1 Die zwölf `byRegexp`-Farb-Overrides in `grafana/dashboards/uwbox-temp-tau-feucht-c.json` auf die neuen Seriennamen anpassen (`^°C …$` beziehungsweise `^% …$`) und die neuen Identitäten `uwbox22`/`uwbox23` verwenden; Verifikation: JSON gültig und kein Override enthält mehr `^value`.
- [x] 4.2 Die vier `byName`-Overrides der Tabelle „Aktuelle Werte" um Einträge für `uwbox22` und `uwbox23` ergänzen; Verifikation: neue Identitäten erscheinen mit denselben Farben wie ihre alten Gegenstücke und die alten Einträge bleiben erhalten (6 Overrides, `#37872d`/`#f2cc0c`).
- [x] 4.3 Nach dem Provisioning-Reload die Farben im Public Dashboard prüfen; Verifikation: 15 sichtbare Legenden, alle Farben korrekt, 0 Fehler (Playwright), alte und neue uwbox22/23 identisch eingefärbt.

## 5. Regressionstests

- [x] 5.1 Statische Prüfung in `tests/check-grafana-legends.py` ergänzen: alle Zeitreihen-Abfragen verwenden einen Alias für `value`, behalten `FROM sensors` und `$__timeFilter(time)`, und keine Farb-Overrides matchen mehr auf `value`; Verifikation: `python3 tests/check-grafana-legends.py` → OK (14 Alias-Abfragen, 24 Farb-Overrides).
- [x] 5.2 Playwright-Test für Legendre in `tests/specs/grafana-legends.spec.ts` ergänzen; Verifikation: 2/2 Tests gegen die produktive URL grün, keine Legendre mit `value`-Präfix, `°C`- und `%`-Serien vorhanden.
- [x] 5.3 Playwright-Test für Farben im selben Spec ergänzen; Verifikation: jede Identität hat die erwartete Farbe und alte sowie neue uwbox22/23 sind identisch eingefärbt.

## Workflow follow-up

- Nach Review und Abnahme den Change mit `openspec-archive-change` archivieren.
- Nach dem Archivieren das Ergebnis gegen die main specs verifizieren.
