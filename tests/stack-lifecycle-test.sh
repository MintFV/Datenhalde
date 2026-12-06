#!/bin/bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
TEST_ENV="$SCRIPT_DIR/.testenv"
MANAGEMENT_SCRIPT="$ROOT_DIR/mintfv.sh"

fail() {
    echo "[FAIL] $1" >&2
    exit 1
}

pass() {
    echo "[PASS] $1"
}

[ -f "$TEST_ENV" ] || fail "tests/.testenv fehlt"
[ -f "$MANAGEMENT_SCRIPT" ] || fail "mintfv.sh fehlt"
grep -q '^DOMAIN=test.example.com$' "$TEST_ENV" || fail "tests/.testenv enthält keine Dummy-Domain"

TMP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/mintfv-lifecycle-test.XXXXXX")
PROJECT="mintfv-lifecycle-test-$$"

cleanup() {
    COMPOSE_PROJECT_NAME="$PROJECT" docker compose -f "$TMP_DIR/docker-compose.yaml" down --remove-orphans >/dev/null 2>&1 || true
    COMPOSE_PROJECT_NAME="${PROJECT}-fail" docker compose -f "$TMP_DIR/failure/docker-compose.yaml" down --remove-orphans >/dev/null 2>&1 || true
    rm -rf "$TMP_DIR"
}
trap cleanup EXIT

pass "Szenario: nginx-Abhängigkeiten in docker-compose.yaml"
STATIC_DIR="$TMP_DIR/static"
mkdir -p "$STATIC_DIR"
cp "$ROOT_DIR/docker-compose.yaml" "$STATIC_DIR/docker-compose.yaml"
printf "SMTP_PASSWORD=''\n" >"$STATIC_DIR/.env.smtp.password"
docker compose -f "$STATIC_DIR/docker-compose.yaml" config --format json 2>/dev/null | python3 -c '
import json
import sys

config = json.load(sys.stdin)
depends_on = config.get("services", {}).get("nginx", {}).get("depends_on", {})
expected = {"influxdb", "selfservice", "grafana", "nodered", "decap-cms"}
missing = expected - set(depends_on)
if missing:
    print("Fehlende Abhängigkeiten: " + ", ".join(sorted(missing)), file=sys.stderr)
    sys.exit(1)
' || fail "Statische Abhängigkeitsprüfung fehlgeschlagen"

mkdir -p "$TMP_DIR/failure"
cp "$MANAGEMENT_SCRIPT" "$TMP_DIR/mintfv.sh"
cp "$MANAGEMENT_SCRIPT" "$TMP_DIR/failure/mintfv.sh"

cat >"$TMP_DIR/docker-compose.yaml" <<'YAML'
services:
  web:
    image: nginx:1.29.4-alpine
    healthcheck:
      test: ["CMD-SHELL", "wget -q -O /dev/null http://127.0.0.1:80/ || exit 1"]
      interval: 2s
      timeout: 2s
      retries: 5
      start_period: 2s
  certbot-init:
    image: alpine:3.20
    command: ["sh", "-c", "echo init-ok"]
  nginx:
    image: nginx:1.29.4-alpine
    depends_on:
      certbot-init:
        condition: service_completed_successfully
      web:
        condition: service_started
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
    healthcheck:
      test: ["CMD-SHELL", "wget -q -O /dev/null http://127.0.0.1:80/ || exit 1"]
      interval: 2s
      timeout: 2s
      retries: 5
      start_period: 2s
YAML

cat >"$TMP_DIR/nginx.conf" <<'CONF'
events {}
http {
    server {
        listen 80;
        location / {
            proxy_pass http://web:80/;
        }
    }
}
CONF

cat >"$TMP_DIR/failure/docker-compose.yaml" <<'YAML'
services:
  failing:
    image: alpine:3.20
    command: ["sleep", "3600"]
    healthcheck:
      test: ["CMD-SHELL", "exit 1"]
      interval: 1s
      timeout: 1s
      retries: 1
YAML

cd "$TMP_DIR"
export COMPOSE_PROJECT_NAME="$PROJECT"
export MINTFV_ENV_FILE="$TEST_ENV"

pass "Szenario: Recreate ist betriebsbereit"
output=$(./mintfv.sh recreate 2>&1)
grep -q 'Alle Dienste sind betriebsbereit' <<<"$output" || fail "Recreate meldet nicht Alle Dienste sind betriebsbereit"
grep -q 'Reloading nginx' <<<"$output" || fail "Recreate lädt nginx nicht neu"

pass "Szenario: Keine Dienste in Created oder health: starting"
status=$(docker compose ps -a --format '{{.Status}}')
if grep -qE 'Created|health: starting' <<<"$status"; then
    fail "Dienste nach Recreate nicht vollständig betriebsbereit"
fi

pass "Szenario: Stop erhält die Container"
./mintfv.sh stop >/dev/null 2>&1
container_count=$(docker compose ps -a --format '{{.Name}}' | wc -l | tr -d ' ')
[ "$container_count" -gt 0 ] || fail "Stop hat Container entfernt"

pass "Szenario: Start nach compose stop"
output=$(./mintfv.sh start 2>&1)
grep -q 'Alle Dienste sind betriebsbereit' <<<"$output" || fail "Start meldet nicht Alle Dienste sind betriebsbereit"
status=$(docker compose ps -a --format '{{.Status}}')
if grep -qE 'Created|health: starting' <<<"$status"; then
    fail "Dienste nach Start nicht vollständig betriebsbereit"
fi
nginx_logs=$(docker logs "${PROJECT}-nginx-1" 2>&1 || true)
if grep -q 'host not found in upstream' <<<"$nginx_logs"; then
    fail "nginx startete vor einem Upstream"
fi

pass "Szenario: Status"
./mintfv.sh status >/dev/null 2>&1

pass "Szenario: Fehlerfall wird benannt"
cd "$TMP_DIR/failure"
export COMPOSE_PROJECT_NAME="${PROJECT}-fail"
if output=$(./mintfv.sh start 2>&1); then
    fail "Fehlerfall wurde nicht erkannt"
fi
grep -q 'failing' <<<"$output" || fail "Fehlermeldung nennt den Dienst nicht"
grep -q 'Zeitüberschreitung' <<<"$output" || fail "Fehlermeldung nennt keine Zeitüberschreitung"

echo "Alle Szenarien bestanden."
