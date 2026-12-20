# Design

## Context

Die Dashboards werden über den Grafana-File-Provider aus `grafana/dashboards/`
geladen und alle zehn Sekunden neu eingelesen. Das im Selfservice-iframe
eingebettete Dashboard „mintfv - Umweltbox Übersicht" definiert seine drei
Zeitreihen-Panels mit `SELECT time, value, tenant_id AS metric`. Grafana
setzt daraus Legendeneinträge der Form `value <tenant_id>` zusammen. Die
Messwerte, Filter und die Template-Variable `tenant` sind korrekt; die
Beschriftung ist das einzige Problem. Details und Motivation siehe
`proposal.md`, die Verhaltensanforderungen siehe
`specs/grafana-dashboards/spec.md`.

## Goals / Non-Goals

**Goals:**

- Legendre der Temperatur-, Feuchte- und Taupunkt-Zeitreihen ohne das Präfix `value`
- Einheit der Messgröße in der Beschriftung erkennbar
- Farbzuordnung bleibt pro Identität über alle Panels stabil
- Gleiche Prüfung für alle provisionierten Dashboard-Dateien

**Non-Goals:**

- Keine Änderung an InfluxDB-Daten, Line Protocol oder Abfragefiltern
- Keine Änderung an Dashboard-Titeln, UIDs, Grafana-Berechtigungen oder der
  Template-Variable
- Kein Eingriff in das Smoketest-Dashboard, sofern dort kein `value`-Präfix in
  einer Zeitreihen-Legende auftritt

## Decisions

- **Beschriftung in der Abfrage auflösen, nicht im Datenbestand.** Die
  Messspalte erhält in den betroffenen `rawSql`-Abfragen einen lesbaren Namen;
  die `metric`-Spalte liefert weiterhin die Geräte- oder Tenant-Bezeichnung.
  Alternative wäre ein Grafana-Transform (`renameByRegex`), der `value ` aus
  den Seriennamen entfernt. Die Abfragelösung bleibt im provisioningierten
  Repo sichtbar und kommt ohne Laufzeit-Transform aus. Falls der Alias in der
  InfluxDB-3-SQL-Datasource nicht wie erwartet in der Legende ankommt, wird
  der Transform als Rückfall verwendet; das Verhalten bleibt gleich.
- **Einheit pro Panel.** Der Alias enthält die Einheit der jeweiligen Messgröße
  (`°C` beziehungsweise `%`), damit die Legende auch ohne Panel-Titel
  verständlich ist. Alternativ könnte die Einheit nur über das Feld `unit`
  der Grafana-Field-Config gesetzt werden; das ändert die Legende aber nicht.
- **Farb-Overrides auf neue Seriennamen umstellen.** In
  `uwbox-temp-tau-feucht-c.json` matchen die zwölf `byRegexp`-Overrides auf
  `^value <Identität>$`; nach dem Alias heißen die Serien `°C <Identität>`
  beziehungsweise `% <Identität>`. Die Muster werden entsprechend angepasst,
  `de-hh-mintfv-uwbox22` und `de-hh-mintfv-uwbox23` durch `uwbox22` und
  `uwbox23` ersetzt und die vier `byName`-Overrides der Tabelle um die neuen
  Identitäten ergänzt. Die alten Einträge bleiben, solange sie im
  Beobachtungsfenster sichtbar sind. Grafanas automatische Palette wurde
  verworfen, weil sie Farben bei Daten- oder Reihenfolgeänderungen wechselt.
- **Repo ist die Quelle.** Änderungen gehen ausschließlich in die
  Dashboard-JSON-Dateien, nie direkt in die Grafana-Oberfläche, weil der
  File-Provider die Oberflächenänderungen beim nächsten Reload überschreibt.
- **Nur betroffene Panels ändern.** Die übrigen Abfragen bleiben bytegleich,
  um Regressionen in den bestehenden Anforderungen an `grafana-dashboards`
  zu vermeiden.

## Risks / Trade-offs

- **Grafana erzeugt den Seriennamen abweichend von der Annahme** → nach dem
  Deploy im iframe und über die Grafana-API prüfen; Rückfall auf den
  `renameByRegex`-Transform.
- **Ein leerer oder Einheiten-Alias wird von der SQL-Datasource nicht
  akzeptiert** → Abfrage mit `python -m json.tool` und einer InfluxDB-3-Abfrage
  gegen `sensors` validieren, bevor das Dashboard provisioniert wird.
- **Farbmuster passt nicht zur Einheit des Panels** → `°C` für Temperatur und
  Taupunkt, `%` für Feuchte verwenden und alle drei Panels plus Tabelle prüfen.
- **Provisioning-Reload überschreibt manuelle Korrekturen** → nur die
  eingecheckte Datei ändern und nach dem Pull den Reload abwarten.
- **UID oder Titel ändern sich versehentlich** → beide Werte vor und nach der
  Änderung vergleichen; das Dashboard muss weiterhin „mintfv - Umweltbox
  Übersicht" heißen.

## Migration Plan

1. `grafana/dashboards/mintfv-dashboard.json` und gegebenenfalls weitere
   betroffene Dashboard-Dateien im Repo anpassen.
2. JSON-Gültigkeit prüfen und die geänderten `rawSql`-Abfragen gegen InfluxDB
   ausführen; Punktzahlen und Zeitfenster unverändert.
3. Auf mintfv `git pull`; der File-Provider übernimmt die Dateien innerhalb
   von zehn Sekunden. Falls Grafana nicht neu lädt, Grafana neu erzeugen.
4. Farb-Overrides im selben Dashboard anpassen und nach dem Reload in allen
   drei Zeitreihen und der Wertetabelle prüfen.
5. Im iframe und in der Dashboard-Liste prüfen: Legendre ohne `value`,
   Messwerte vorhanden, Tenant-Auswahl gefüllt, Farben stabil.
6. Rollback: Dashboard-Datei zurücksetzen und erneut provisionieren lassen;
   Daten sind nicht betroffen.
