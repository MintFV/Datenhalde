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
import math
import re
import sys
import urllib.parse
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import requests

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
    base = datetime.fromisoformat(match.group(1)).replace(tzinfo=UTC)
    fraction = (match.group(2) or "").ljust(9, "0")[:9]
    return int(base.timestamp()) * 1_000_000_000 + int(fraction)


def format_field(value: str) -> str | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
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
    base = config.base_url.rstrip("/")
    if urllib.parse.urlsplit(base).scheme not in {"http", "https"}:
        raise ValueError("base_url muss HTTP oder HTTPS verwenden")
    try:
        response = requests.post(
            f"{base}{path}",
            data=body,
            headers={
                "Authorization": f"Bearer {config.token}",
                "Content-Type": content_type,
            },
            timeout=120,
        )
    except requests.RequestException as error:
        raise RuntimeError(str(error)) from error
    if response.status_code >= 400:
        raise RuntimeError(f"HTTP {response.status_code}: {response.text}")
    return response.content


def query_csv(
    config: MigrationConfig,
    sql: str,
    params: dict[str, str] | None = None,
) -> list[dict[str, str]]:
    request: dict[str, object] = {"db": config.database, "q": sql, "format": "csv"}
    if params is not None:
        request["params"] = params
    body = json.dumps(request).encode("utf-8")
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
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def source_rows(
    config: MigrationConfig,
    start: datetime,
    end: datetime,
) -> list[dict[str, str]]:
    sql = (
        "SELECT time, category, sensor_type, value FROM sensors "
        "WHERE tenant_id = $tenant AND time >= $start AND time < $end ORDER BY time"
    )
    return query_csv(
        config,
        sql,
        {"tenant": config.old_tenant, "start": iso(start), "end": iso(end)},
    )


def migrated_count(
    config: MigrationConfig,
    start: datetime,
    end: datetime,
) -> int:
    sql = (
        "SELECT count(*) AS n FROM sensors "
        "WHERE tenant_id = $tenant AND device_id = $device "
        "AND time >= $start AND time < $end"
    )
    rows = query_csv(
        config,
        sql,
        {
            "tenant": config.new_tenant,
            "device": config.new_device,
            "start": iso(start),
            "end": iso(end),
        },
    )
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
        start=datetime.fromisoformat(args.start).replace(tzinfo=UTC),
        end=datetime.fromisoformat(args.end).replace(tzinfo=UTC),
        window=timedelta(days=args.days),
        batch_size=args.batch_size,
        dry_run=args.dry_run,
    )


def main(argv: Sequence[str] | None = None) -> int:
    config = parse_args(argv)
    return run(config)


if __name__ == "__main__":
    raise SystemExit(main())
