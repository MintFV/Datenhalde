#!/usr/bin/env python3
"""Prüft, dass provisionierte Grafana-Dashboards nur lesende Abfragen enthalten."""

import json
import sys
from collections.abc import Iterator
from pathlib import Path

DASHBOARDS = Path(__file__).resolve().parent.parent / "grafana" / "dashboards"
SQL_KEYWORDS = (
    "SELECT",
    "WITH",
    "SHOW",
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "CREATE",
    "ALTER",
    "TRUNCATE",
)


def looks_like_sql(value: str) -> bool:
    return value.strip().upper().startswith(SQL_KEYWORDS)


def iter_queries(node: object) -> Iterator[str]:
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "rawSql" and isinstance(value, str):
                yield value
            elif key == "query" and isinstance(value, str) and looks_like_sql(value):
                yield value
            else:
                yield from iter_queries(value)
    elif isinstance(node, list):
        for item in node:
            yield from iter_queries(item)


def is_read_only(query: str) -> bool:
    stripped = query.strip().lstrip("(").upper()
    return stripped.startswith("SELECT") or stripped.startswith("WITH")


def main() -> int:
    failures: list[str] = []
    checked = 0
    for path in sorted(DASHBOARDS.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for query in iter_queries(data):
            checked += 1
            if not is_read_only(query):
                failures.append(f"{path.name}: {query[:100]!r}")

    if failures:
        for failure in failures:
            print(f"FEHLER: nicht-lesende Abfrage in {failure}", file=sys.stderr)
        return 1
    print(
        f"OK: {checked} Abfragen in {len(list(DASHBOARDS.glob('*.json')))} Dashboards sind lesend."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
