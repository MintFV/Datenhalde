#!/usr/bin/env python3
import json
import re
import sys
from pathlib import Path

DASHBOARDS = Path(__file__).resolve().parent.parent / "grafana" / "dashboards"
EXPECTED_COLORS = {
    "uwbox01": "#8e44ad",
    "uwbox22": "#37872d",
    "de-hh-mintfv-uwbox22": "#37872d",
    "uwbox23": "#f2cc0c",
    "de-hh-mintfv-uwbox23": "#f2cc0c",
    "de-hh-mintfv-uwbox02": "#ff780a",
}
TABLE_NEW_IDENTITIES = ("uwbox22", "uwbox23")


def iter_panels(nodes):
    for panel in nodes:
        yield panel
        yield from iter_panels(panel.get("panels", []))


def identity_from_matcher(matcher):
    option = str(matcher.get("options", ""))
    if matcher.get("id") == "byName":
        return option
    if (
        matcher.get("id") == "byRegexp"
        and option.startswith("^")
        and option.endswith("$")
    ):
        return option[1:-1].split()[-1]
    return ""


def main() -> int:
    failures = []
    aliases = 0
    color_overrides = 0
    table_identities = set()
    for path in sorted(DASHBOARDS.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for panel in iter_panels(data.get("panels", [])):
            title = panel.get("title", "")
            for target in panel.get("targets", []):
                sql = target.get("rawSql", "")
                if not sql or panel.get("type") != "timeseries":
                    continue
                if path.name == "mintfv-smoketest.json":
                    continue
                if re.search(r"(?m)^\s*value\s*,", sql):
                    failures.append(f"{path.name}/{title}: value ohne Alias")
                elif 'AS "' not in sql:
                    failures.append(f"{path.name}/{title}: kein lesbarer Alias")
                else:
                    aliases += 1
                if "FROM sensors" not in sql or "$__timeFilter(time)" not in sql:
                    failures.append(f"{path.name}/{title}: Abfragefilter verändert")
            for override in panel.get("fieldConfig", {}).get("overrides", []):
                props = override.get("properties", [])
                if not any(prop.get("id") == "color" for prop in props):
                    continue
                color_overrides += 1
                matcher = override.get("matcher", {})
                option = str(matcher.get("options", ""))
                if "^value" in option:
                    failures.append(f"{path.name}/{title}: Farb-Override auf value")
                identity = identity_from_matcher(matcher)
                if panel.get("type") == "table" and title == "Aktuelle Werte":
                    table_identities.add(identity)
                expected = EXPECTED_COLORS.get(identity)
                if not expected:
                    continue
                actual = next(
                    (
                        prop.get("value", {}).get("fixedColor")
                        for prop in props
                        if prop.get("id") == "color"
                        and isinstance(prop.get("value"), dict)
                    ),
                    None,
                )
                if actual != expected:
                    failures.append(
                        f"{path.name}/{title}: Farbe {identity} = {actual}, erwartet {expected}"
                    )
    for identity in TABLE_NEW_IDENTITIES:
        if identity not in table_identities:
            failures.append(f"Aktuelle Werte: {identity} fehlt als Tabellen-Override")
    if failures:
        for failure in failures:
            print(f"FEHLER: {failure}", file=sys.stderr)
        return 1
    print(f"OK: {aliases} Alias-Abfragen, {color_overrides} Farb-Overrides")
    return 0


if __name__ == "__main__":
    sys.exit(main())
