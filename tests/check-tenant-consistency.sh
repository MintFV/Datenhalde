#!/usr/bin/env bash
set -eu -o pipefail

ROOT="${MINTFV_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
cd "$ROOT"

INFLUX_WINDOW="${INFLUX_WINDOW:-24 hours}"
INFLUXDB_TOKEN="${INFLUXDB_TOKEN:-$(grep -E '^INFLUXDB_TOKEN=' .env | tail -n 1 | cut -d= -f2- | sed -e 's/^"//' -e 's/"$//' -e "s/^'//" -e "s/'$//")}"

command -v docker >/dev/null || {
	echo "FEHLER: docker fehlt im PATH." >&2; exit 1
}
command -v python3 >/dev/null || {
	echo "FEHLER: python3 fehlt im PATH." >&2; exit 1
}
[[ -n "$INFLUXDB_TOKEN" ]] || {
	echo "FEHLER: INFLUXDB_TOKEN fehlt." >&2; exit 1
}

IFS=':' read -r -a compose_files <<<"${COMPOSE_FILES:-$ROOT/docker-compose.yaml}"
compose_args=()
for file in "${compose_files[@]}"; do
	compose_args+=("-f" "$file")
done

is_legacy_tenant() {
	local tenant="$1"
	case "$tenant" in
	de-hh-mintfv-uwbox*) return 0 ;;
	de-sh-privat-uwboxsebo*) return 0 ;;
	BastiBTown | tenant-a | tenant-b | tenant-c) return 0 ;;
	esac
	local item
	IFS=',' read -r -a extra <<<"${LEGACY_TENANTS:-}"
	for item in "${extra[@]}"; do
		item="$(printf '%s' "$item" | tr -d '[:space:]')"
		[[ -n "$item" && "$tenant" == "$item" ]] && return 0
	done
	return 1
}

selfservice_rows="$(
	docker compose "${compose_args[@]}" exec -T selfservice sqlite3 /app/data/selfservice.db \
		"SELECT tenant_id || '|' || status FROM tenants ORDER BY id;" | tr -d '\r'
)"

influx_rows="$(
	docker compose "${compose_args[@]}" exec -T \
		-e INFLUXDB3_AUTH_TOKEN="$INFLUXDB_TOKEN" influxdb \
		influxdb3 query -d mintfv --format json \
		"SELECT DISTINCT tenant_id FROM sensors WHERE time > now() - interval '$INFLUX_WINDOW' ORDER BY tenant_id" |
		python3 -c 'import json,sys
data=json.load(sys.stdin)
for row in data:
    tenant=row.get("tenant_id")
    if tenant:
        print(tenant)'
)"

declare -A selfservice=()
declare -A influx=()
while IFS='|' read -r tenant status; do
	[[ -n "$tenant" ]] && selfservice["$tenant"]="$status"
done <<<"$selfservice_rows"
while read -r tenant; do
	[[ -n "$tenant" ]] && influx["$tenant"]=1
done <<<"$influx_rows"

echo "=== Tenant-Abgleich (Influx-Fenster: $INFLUX_WINDOW) ==="
self_only=0
legacy_allowed=0
unknown=0

while read -r tenant; do
	[[ -n "$tenant" ]] || continue
	if [[ -z "${influx[$tenant]+x}" ]]; then
		echo "SELF_ONLY|${selfservice[$tenant]}|$tenant"
		self_only=$((self_only + 1))
	fi
done < <(printf '%s\n' "${!selfservice[@]}" | sort)

while read -r tenant; do
	[[ -n "$tenant" ]] || continue
	if [[ -z "${selfservice[$tenant]+x}" ]]; then
		if is_legacy_tenant "$tenant"; then
			echo "LEGACY_ALLOWED|$tenant"
			legacy_allowed=$((legacy_allowed + 1))
		else
			echo "UNKNOWN_INFLUX_ONLY|$tenant"
			unknown=$((unknown + 1))
		fi
	fi
done < <(printf '%s\n' "${!influx[@]}" | sort)

echo "ZUSAMMENFASSUNG|selfservice=${#selfservice[@]}|influx=${#influx[@]}|self_only=$self_only|legacy_allowed=$legacy_allowed|unknown=$unknown"

if ((unknown > 0)); then
	echo "FEHLER: Unbekannte InfluxDB-Tenants gefunden." >&2
	exit 1
fi

echo "OK: Keine unbekannten InfluxDB-Tenants."
