#!/usr/bin/env python3
"""Migriert InfluxDB-3-Punkte eines Tenants auf neue Tenant-/Geräte-Tags.

Liest fensterweise über die HTTP-Query-API, ersetzt tenant_id/device_id und
schreibt die Punkte als Line Protocol zurück. Nach jedem Fenster wird die
Anzahl der neuen Punkte gegen die gelesenen Zeilen geprüft.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import urllib.error
import urllib.request
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

MEASUREMENT = "sensors"
TIME_RE = re.compile(
    r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})(?:\.(\d+))?(?:Z|[+-]00:00)?$"
)


@dataclass(frozen=True)
class MigrationConfig:
    base_url: str
    token: str
    database: str
    old_tenant: str
    new_tenant: str
    new_device: str
    start: datetime
    end: datetime
    window: timedelta
    batch_size: int
    dry_run: bool


def escape_tag(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace(",", "\\,")
        .replace(" ", "\\ ")
        .replace("=", "\\=")
    )


def to_nanoseconds(value: str) -> int:
    match = TIME_RE.match(value.strip())
    if match is None:
        raise ValueError(f"Unbekanntes Zeitformat: {value!r}")
    base = datetime.fromisoformat(match.group(1)).replace(tzinfo=timezone.utc)
    fraction = (match.group(2) or "").ljust(9, "0")[:9]
    return int(base.timestamp()) * 1_000_000_000 + int(fraction)


def format_field(value: str) -> str | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number != number or number in (float("inf"), float("-inf")):
        return None
    return repr(number)


def format_line(row: dict[str, str], config: MigrationConfig) -> str | None:
    field_value = format_field(row.get("value", ""))
    timestamp = row.get("time", "")
    if field_value is None or not timestamp:
        return None
    tags = {
        "tenant_id": config.new_tenant,
        "device_id": config.new_device,
        "category": row.get("category", ""),
        "sensor_type": row.get("sensor_type", ""),
    }
    tag_part = ",".join(
        f"{key}={escape_tag(value)}" for key, value in tags.items() if value
    )
    return f"{MEASUREMENT},{tag_part} value={field_value} {to_nanoseconds(timestamp)}"


def windows(config: MigrationConfig) -> Iterator[tuple[datetime, datetime]]:
    current = config.start
    while current < config.end:
        end = min(current + config.window, config.end)
        yield current, end
        current = end


def _http(
    config: MigrationConfig,
    path: str,
    body: bytes,
    content_type: str,
) -> bytes:
    request = urllib.request.Request(
        f"{config.base_url.rstrip('/')}{path}",
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {config.token}",
            "Content-Type": content_type,
            "Accept": "application/json, text/csv",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return response.read()
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")
        raise RuntimeError(f"HTTP {error.code}: {detail}") from error


def query_csv(config: MigrationConfig, sql: str) -> list[dict[str, str]]:
    body = json.dumps({"db": config.database, "q": sql, "format": "csv"}).encode(
        "utf-8"
    )
    raw = _http(config, "/api/v3/query_sql", body, "application/json")
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))


def write_lines(config: MigrationConfig, lines: Sequence[str]) -> None:
    body = ("\n".join(lines) + "\n").encode("utf-8")
    _http(
        config,
        f"/api/v3/write_lp?db={config.database}&precision=nanosecond",
        body,
        "text/plain",
    )


def iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def source_rows(
    config: MigrationConfig,
    start: datetime,
    end: datetime,
) -> list[dict[str, str]]:
    sql = (
        "SELECT time, category, sensor_type, value FROM sensors "
        f"WHERE tenant_id = '{config.old_tenant}' "
        f"AND time >= '{iso(start)}' AND time < '{iso(end)}' "
        "ORDER BY time"
    )
    return query_csv(config, sql)


def migrated_count(
    config: MigrationConfig,
    start: datetime,
    end: datetime,
) -> int:
    sql = (
        "SELECT count(*) AS n FROM sensors "
        f"WHERE tenant_id = '{config.new_tenant}' "
        f"AND device_id = '{config.new_device}' "
        f"AND time >= '{iso(start)}' AND time < '{iso(end)}'"
    )
    rows = query_csv(config, sql)
    return int(rows[0]["n"]) if rows else 0


def run(config: MigrationConfig) -> int:
    total_rows = 0
    total_written = 0
    for start, end in windows(config):
        rows = source_rows(config, start, end)
        lines = [line for row in rows if (line := format_line(row, config))]
        label = f"{iso(start)} .. {iso(end)}"
        if not rows:
            print(f"{label}: keine Daten")
            continue
        if config.dry_run:
            print(f"{label}: {len(rows)} gelesen, {len(lines)} schreibbar (dry-run)")
            total_rows += len(rows)
            continue
        for offset in range(0, len(lines), config.batch_size):
            write_lines(config, lines[offset : offset + config.batch_size])
        new_count = migrated_count(config, start, end)
        print(
            f"{label}: {len(rows)} gelesen, {len(lines)} geschrieben, {new_count} im Ziel"
        )
        if new_count < len(lines):
            print(
                "FEHLER: Ziel enthält weniger Punkte als geschrieben.", file=sys.stderr
            )
            return 1
        total_rows += len(rows)
        total_written += len(lines)
    print(f"Fertig: {total_rows} gelesen, {total_written} geschrieben.")
    return 0


def parse_args(argv: Sequence[str] | None = None) -> MigrationConfig:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://influxdb:8181")
    parser.add_argument("--token-file", required=True)
    parser.add_argument("--database", default="mintfv")
    parser.add_argument("--old-tenant", required=True)
    parser.add_argument("--new-tenant", required=True)
    parser.add_argument("--new-device", required=True)
    parser.add_argument("--start", required=True)
    parser.add_argument("--end", required=True)
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--batch-size", type=int, default=1000)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    with open(args.token_file, encoding="utf-8") as handle:
        token = json.load(handle)["token"]

    return MigrationConfig(
        base_url=args.base_url,
        token=token,
        database=args.database,
        old_tenant=args.old_tenant,
        new_tenant=args.new_tenant,
        new_device=args.new_device,
        start=datetime.fromisoformat(args.start).replace(tzinfo=timezone.utc),
        end=datetime.fromisoformat(args.end).replace(tzinfo=timezone.utc),
        window=timedelta(days=args.days),
        batch_size=args.batch_size,
        dry_run=args.dry_run,
    )


def main(argv: Sequence[str] | None = None) -> int:
    config = parse_args(argv)
    return run(config)


if __name__ == "__main__":
    raise SystemExit(main())
