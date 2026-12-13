#!/bin/sh
set -e

echo "=== MintFV Selfservice ==="

# SELFSERVICE_SECRET_KEY Validierung (fail-fast)
if [ -z "${SELFSERVICE_SECRET_KEY}" ] || [ "${SELFSERVICE_SECRET_KEY}" = "change-me-in-production" ]; then
	echo "FEHLER: SELFSERVICE_SECRET_KEY muss gesetzt sein und darf nicht den Default-Wert haben."
	echo "Generiere einen sicheren Key mit: python3 -c \"import secrets; print(secrets.token_hex(32))\""
	exit 1
fi

# Datenbank-Migrationen ausführen
echo "Running database migrations..."
DB_FILE="/app/data/selfservice.db"
if [ -f "$DB_FILE" ]; then
	# Prüfe ob alembic_version-Tabelle existiert (= bereits gemanagt)
	if ! sqlite3 "$DB_FILE" "SELECT 1 FROM alembic_version LIMIT 1" 2>/dev/null; then
		echo "Existing DB without migration history — stamping current revision..."
		flask --app 'app:create_app()' db stamp head
	fi
fi
flask --app 'app:create_app()' db upgrade
echo "Migrations complete."

echo "Seeding platform admin..."
flask --app 'app:create_app()' seed-platform-admin

echo "Starting gunicorn on port 5000..."

exec gunicorn \
	--bind 0.0.0.0:5000 \
	--workers 2 \
	--timeout 120 \
	--access-logfile - \
	--error-logfile - \
	--log-level info \
	"app:create_app()"
