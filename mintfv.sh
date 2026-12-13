#!/bin/bash
# MintFV Management Script
# Init.d-style control script for Docker Compose services

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

CONFIG_FILE="${MINTFV_ENV_FILE:-.env}"
COMPOSE_FILE="docker-compose.yaml"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Helper functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

HEALTH_WAIT_TIMEOUT="${HEALTH_WAIT_TIMEOUT:-180}"

service_is_ready() {
    local service="$1"
    local line status
    line=$(docker compose ps -a --format '{{.Service}}\t{{.Status}}' "$service" 2>/dev/null | head -n 1)
    status=${line#*$'\t'}

    case "$status" in
        "Exited (0)"*)
            [ "$service" = "certbot-init" ] && return 0
            return 1
            ;;
        "Up"*)
            if [[ "$status" == *"(health: starting)"* ]] || [[ "$status" == *"(unhealthy)"* ]]; then
                return 1
            fi
            return 0
            ;;
        *)
            return 1
            ;;
    esac
}

wait_for_healthy() {
    local services service deadline
    local -a pending=()

    services=$(docker compose config --services 2>/dev/null)
    deadline=$((SECONDS + HEALTH_WAIT_TIMEOUT))

    while :; do
        pending=()
        while IFS= read -r service; do
            [ -z "$service" ] && continue
            if ! service_is_ready "$service"; then
                pending+=("$service")
            fi
        done <<< "$services"

        if [ ${#pending[@]} -eq 0 ]; then
            log_info "✓ Alle Dienste sind betriebsbereit"
            return 0
        fi

        if [ "$SECONDS" -ge "$deadline" ]; then
            log_error "Zeitüberschreitung: folgende Dienste sind nicht betriebsbereit: ${pending[*]}"
            docker compose ps -a || true
            for service in "${pending[@]}"; do
                log_error "Letzte Logs: $service"
                docker compose logs --tail 20 "$service" 2>/dev/null || true
            done
            return 1
        fi

        log_info "Warte auf: ${pending[*]}"
        sleep 5
    done
}

check_requirements() {
    if ! command -v docker &> /dev/null; then
        log_error "docker not found. Please install Docker first."
        exit 1
    fi

    if ! docker compose version &> /dev/null; then
        log_error "docker compose not found. Please install Docker Compose plugin."
        exit 1
    fi

    if [ ! -f "$CONFIG_FILE" ]; then
        log_error "Configuration file $CONFIG_FILE not found."
        log_info "Please copy env.example to $CONFIG_FILE and adjust the values."
        exit 1
    fi
}

load_config() {
    # Load from .env file
    if [ -f "$CONFIG_FILE" ]; then
        # Export all variables from .env
        set -a
        # shellcheck source=/dev/null
        source "$CONFIG_FILE"
        set +a
    else
        log_error "$CONFIG_FILE file not found"
        exit 1
    fi

    # Validate required variables
    if [ -z "$DOMAIN" ] || [ -z "$EMAIL" ]; then
        log_error "DOMAIN and EMAIL must be set in $CONFIG_FILE"
        exit 1
    fi

    log_info "Configuration loaded:"
    log_info "  Domain: $DOMAIN"
    log_info "  Email: $EMAIL"
    log_info "  Timezone: $TZ"
}

init_directories() {
    log_info "Initializing directory structure..."

    # Create required directories
    mkdir -p nginx/{conf,html,logs}
    mkdir -p certbot/{conf,www,logs}

    # Set permissions for log directories
    chmod 775 nginx/logs certbot/logs 2>/dev/null || true

    log_info "Directory structure created"
}

init_ssl() {
    log_info "Initializing SSL certificates..."

    log_info "Using Let's Encrypt PRODUCTION environment"

    # Start certbot-init to create dummy certificates
    docker compose up -d certbot-init

    log_info "Waiting for certificate initialization..."
    sleep 5

    # Check if initialization was successful
    if docker compose ps certbot-init | grep -q "healthy"; then
        log_info "✓ Dummy certificates created successfully"
    else
        log_error "Certificate initialization failed"
        docker compose logs certbot-init
        exit 1
    fi
}

request_real_certificate() {
    log_info "Requesting real SSL certificate from Let's Encrypt..."

    # Request certificate using webroot method with proper certbot entrypoint
    docker compose run --rm --entrypoint="certbot" certbot certonly \
        --webroot \
        --webroot-path=/var/www/certbot \
        --email "$EMAIL" \
        --agree-tos \
        --no-eff-email \
        --key-type rsa \
        -d "$DOMAIN" || {
        log_error "Certificate request failed"
        log_info "Check if:"
        log_info "  1. Domain $DOMAIN points to this server"
        log_info "  2. Port 80 is accessible from the internet"
        log_info "  3. nginx is running and healthy"
        return 1
    }

    log_info "✓ Real certificate obtained successfully"

    # Fix permissions for certificate files
    log_info "Setting certificate file permissions..."
    chown -R root:2100 ./certbot/conf 2>/dev/null || true
    find ./certbot/conf -type d -exec chmod 750 {} \; 2>/dev/null || true
    find ./certbot/conf -type f -exec chmod 640 {} \; 2>/dev/null || true
    chmod g+r ./certbot/conf/archive/*/privkey*.pem 2>/dev/null || true

    # Restart nginx to load new certificates
    log_info "Restarting nginx to load new certificates..."
    docker compose restart nginx

    # Wait for nginx to become healthy
    sleep 5
    if docker compose ps nginx | grep -q "healthy"; then
        log_info "✓ nginx restarted successfully with new certificates"
    else
        log_warn "nginx may have issues loading the new certificates"
        docker compose logs nginx | tail -10
    fi
}


request_real_certificate_force() {
    log_info "Force renewing SSL certificate from Let's Encrypt..."

    # Request certificate using webroot method with force renewal
    docker compose run --rm --entrypoint="certbot" certbot certonly \
        --webroot \
        --webroot-path=/var/www/certbot \
        --email "$EMAIL" \
        --agree-tos \
        --no-eff-email \
        --key-type rsa \
        --force-renewal \
        -d "$DOMAIN" || {
        log_error "Certificate force renewal failed"
        log_info "Check if:"
        log_info "  1. Domain $DOMAIN points to this server"
        log_info "  2. Port 80 is accessible from the internet"
        log_info "  3. nginx is running and healthy"
        return 1
    }

    log_info "✓ Certificate force renewed successfully"

    # Fix permissions for certificate files
    log_info "Setting certificate file permissions..."
    chown -R root:2100 ./certbot/conf 2>/dev/null || true
    find ./certbot/conf -type d -exec chmod 750 {} \; 2>/dev/null || true
    find ./certbot/conf -type f -exec chmod 640 {} \; 2>/dev/null || true
    chmod g+r ./certbot/conf/archive/*/privkey*.pem 2>/dev/null || true

    # Restart nginx to load new certificates
    log_info "Restarting nginx to load new certificates..."
    docker compose restart nginx

    # Wait for nginx to become healthy
    sleep 5
    if docker compose ps nginx | grep -q "healthy"; then
        log_info "✓ nginx restarted successfully with new certificates"
    else
        log_warn "nginx may have issues loading the new certificates"
        docker compose logs nginx | tail -10
    fi
}

enable_ssl() {
    log_info "Enabling SSL configuration..."

    # Create ssl.conf from template
    if [ -f nginx/conf/ssl.conf.example ]; then
        sed "s/DOMAIN_PLACEHOLDER/$DOMAIN/g" nginx/conf/ssl.conf.example > nginx/conf/ssl.conf

        # Backup default.conf
        if [ -f nginx/conf/default.conf ]; then
            mv nginx/conf/default.conf nginx/conf/default.conf.disabled
            log_info "HTTP-only config disabled"
        fi

        log_info "✓ SSL configuration enabled"
    else
        log_error "SSL template not found: nginx/conf/ssl.conf.example"
        return 1
    fi
}

disable_ssl() {
    log_info "Disabling SSL configuration..."

    # Restore default.conf
    if [ -f nginx/conf/default.conf.disabled ]; then
        mv nginx/conf/default.conf.disabled nginx/conf/default.conf
    fi

    # Remove ssl.conf
    if [ -f nginx/conf/ssl.conf ]; then
        mv nginx/conf/ssl.conf nginx/conf/ssl.conf.disabled
    fi

    log_info "✓ SSL configuration disabled (HTTP only)"
}

start_services() {
    log_info "Starting MintFV services..."
    if [ -z "$(docker compose ps -a --format '{{.Name}}' 2>/dev/null)" ]; then
        log_warn "Keine Container vorhanden – Initialisierung mit up -d"
        docker compose up -d
    else
        docker compose start
    fi

    wait_for_healthy
    docker compose ps -a
}

stop_services() {
    log_info "Stopping MintFV services..."
    docker compose stop
    log_info "✓ Services stopped"
}

restart_services() {
    log_info "Restarting MintFV services..."
    stop_services
    start_services
}

recreate_services() {
    log_info "Recreating MintFV services..."
    docker compose up -d
    wait_for_healthy

    log_info "Reloading nginx..."
    docker compose kill -s HUP nginx
    log_info "✓ Services recreated"
    docker compose ps -a
}

show_status() {
    log_info "Service Status:"
    docker compose ps
    echo ""

    log_info "Health Checks:"
    docker compose ps --format "table {{.Name}}\t{{.Status}}"
    echo ""
    log_info "Currently using Let's Encrypt PRODUCTION environment"
}

show_logs() {
    local service="${1:-}"
    if [ -z "$service" ]; then
        docker compose logs -f
    else
        docker compose logs -f "$service"
    fi
}

show_version() {
    log_info "=== MintFV Service Versions ==="
    echo ""

    # Parse docker-compose.yaml for service images, excluding helper services
    local helper_services=("certbot-init" "mosquitto-admin")
    local service_name=""
    local image=""

    while IFS= read -r line; do
        # Match service names (lines starting with 2 spaces and ending with :)
        if [[ "$line" =~ ^[[:space:]]{2}([a-zA-Z0-9_-]+):[[:space:]]*$ ]]; then
            service_name="${BASH_REMATCH[1]}"
        # Match image lines
        elif [[ "$line" =~ ^[[:space:]]+image:[[:space:]]+(.+)$ ]]; then
            image="${BASH_REMATCH[1]}"

            # Skip helper services and networks section
            local skip=false
            for helper in "${helper_services[@]}"; do
                if [[ "$service_name" == "$helper" ]]; then
                    skip=true
                    break
                fi
            done

            if [[ "$skip" == false ]] && [[ "$service_name" != "mintfv-network" ]]; then
                printf "%-15s %s\n" "$service_name:" "$image"
            fi
        fi
    done < "$COMPOSE_FILE"

    echo ""
    log_info "=== Application Versions ==="

    # Check if services are running and get application versions
    local running_services
    running_services=$(docker compose ps --services --filter status=running 2>/dev/null || true)

    if [[ -z "$running_services" ]]; then
        echo "No services are currently running. Start services with: $0 start"
    else
        # Nginx version
        if echo "$running_services" | grep -q "^nginx$"; then
            local nginx_version
            nginx_version=$(docker compose exec -T nginx nginx -v 2>&1 | grep -o "nginx/[0-9.]*" 2>/dev/null || echo "unavailable")
            printf "%-15s %s\n" "nginx:" "$nginx_version"
        fi

        # Mosquitto version
        if echo "$running_services" | grep -q "^mosquitto$"; then
            local mosquitto_version
            mosquitto_version=$(docker compose exec -T mosquitto mosquitto -h 2>&1 | grep -i "mosquitto version" | head -1 2>/dev/null || echo "unavailable")
            printf "%-15s %s\n" "mosquitto:" "${mosquitto_version:-unavailable}"
        fi

        # InfluxDB version (via API)
        if echo "$running_services" | grep -q "^influxdb$"; then
            local influx_version
            influx_version=$(docker compose exec -T influxdb curl -s --max-time 3 http://localhost:8181/ping 2>/dev/null | grep -o '"version":"[^"]*"' | cut -d'"' -f4 || echo "unavailable")
            if [[ -n "$influx_version" && "$influx_version" != "unavailable" ]]; then
                printf "%-15s InfluxDB %s\n" "influxdb:" "$influx_version"
            else
                printf "%-15s %s\n" "influxdb:" "unavailable"
            fi
        fi

        # Grafana version (via binary)
        if echo "$running_services" | grep -q "^grafana$"; then
            local grafana_version
            grafana_version=$(docker compose exec -T grafana grafana --version 2>/dev/null | grep -o "grafana version [0-9.]*" | cut -d' ' -f3 || echo "unavailable")
            if [[ -n "$grafana_version" && "$grafana_version" != "unavailable" ]]; then
                printf "%-15s Grafana %s\n" "grafana:" "$grafana_version"
            else
                printf "%-15s %s\n" "grafana:" "unavailable"
            fi
        fi

        # Node-RED version (via binary)
        if echo "$running_services" | grep -q "^nodered$"; then
            local nodered_version
            nodered_version=$(docker compose exec -T nodered node-red --version 2>/dev/null | head -1 | grep -o "Node-RED v[0-9.]*" | cut -d'v' -f2 || echo "unavailable")
            if [[ -n "$nodered_version" && "$nodered_version" != "unavailable" ]]; then
                printf "%-15s Node-RED %s\n" "nodered:" "$nodered_version"
            else
                printf "%-15s %s\n" "nodered:" "unavailable"
            fi
        fi

        # Certbot version
        if echo "$running_services" | grep -q "^certbot$"; then
            local certbot_version
            certbot_version=$(docker compose exec -T certbot certbot --version 2>/dev/null | grep -o "certbot [0-9.]*" || echo "unavailable")
            printf "%-15s %s\n" "certbot:" "${certbot_version:-unavailable}"
        fi

        # SMTP Relay (Exim) version
        if echo "$running_services" | grep -q "^smtp-relay$"; then
            local exim_version
            exim_version=$(docker compose exec -T smtp-relay exim -bV 2>/dev/null | head -1 | grep -o "Exim version [0-9.]*" || echo "unavailable")
            printf "%-15s %s\n" "smtp-relay:" "${exim_version:-unavailable}"
        fi
    fi

    echo ""
    log_info "=== System Information ==="
    echo "Docker Version: $(docker --version | cut -d' ' -f3 | tr -d ',')"
    echo "Compose Version: $(docker compose version --short)"
    echo "Script Location: $SCRIPT_DIR"
}


cleanup() {
    log_warn "=== Cleanup ==="
    log_warn "This will remove all containers, volumes, and generated data"
    echo ""
    read -p "Are you sure? (yes/no): " -r

    if [ "$REPLY" != "yes" ]; then
        log_info "Cleanup cancelled"
        return 0
    fi

    log_info "Stopping and removing containers..."
    docker compose down -v

    log_info "Removing generated files..."
    rm -rf certbot/conf/* certbot/logs/* nginx/logs/* 2>/dev/null || true

    log_info "✓ Cleanup complete"
}

test_email() {
    log_info "=== SMTP Relay Email Test ==="
    
    # Check if smtp-relay is running
    if ! docker compose ps smtp-relay | grep -q "Up"; then
        log_error "smtp-relay service is not running"
        log_info "Start services with: $0 start"
        exit 1
    fi
    
    # Get recipient from parameter or ask interactively
    local recipient="${1:-}"
    if [ -z "$recipient" ]; then
        echo ""
        log_info "Enter recipient email address (default: $SMTP_USER_PROVIDER):"
        read -r -p "Recipient: " recipient
        recipient="${recipient:-$SMTP_USER_PROVIDER}"
    fi
    
    # Validate email format (basic check)
    if [[ ! "$recipient" =~ ^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$ ]]; then
        log_error "Invalid email address: $recipient"
        exit 1
    fi
    
    local timestamp
    local date_short
    timestamp=$(date "+%Y-%m-%d %H:%M:%S %Z")
    date_short=$(date "+%Y-%m-%d_%H:%M")
    local from="${SMTP_USER_PROVIDER}"
    local subject="MintFV SMTP Test - ${date_short}"
    
    log_info "Sending test email..."
    log_info "  From:    $from"
    log_info "  To:      $recipient"
    log_info "  Subject: $subject"
    echo ""
    
    # Send email via nc with SMTP protocol
    local smtp_log
    if ! smtp_log=$(docker compose exec -T smtp-relay sh -c "nc -w 10 localhost 8025 << 'SMTP_END'
EHLO ${DOMAIN}
MAIL FROM:<${from}>
RCPT TO:<${recipient}>
DATA
From: MintFV Server <${from}>
To: ${recipient}
Subject: ${subject}
Date: $(date -R)
Content-Type: text/plain; charset=UTF-8

=== MintFV SMTP Relay Test Email ===

This is an automated test email from your MintFV IoT platform.

Timestamp:  ${timestamp}
Server:     ${DOMAIN}
From:       ${from}
To:         ${recipient}
Relay:      smtp-relay (Exim) via smtp.ionos.de:587

--- System Information ---
Docker Network: mintfv_mintfv-network
SMTP Port:      8025 (internal)
Timezone:       ${TZ}

--- Purpose ---
This email verifies that:
✓ SMTP relay container is running
✓ Network connectivity is working
✓ External smarthost (smtp.ionos.de) is reachable
✓ Email delivery pipeline is functional

If you receive this email, your SMTP configuration is working correctly!

--- Next Steps ---
1. Check email headers to verify routing
2. Configure Grafana alerts for monitoring notifications
3. Monitor SMTP logs: docker compose logs smtp-relay

---
MintFV Datenserver | https://${DOMAIN}
.
QUIT
SMTP_END
" 2>&1); then
        log_error "Failed to send email via SMTP relay"
        log_info "Check SMTP relay logs for details:"
        echo ""
        docker compose logs smtp-relay --tail 20
        exit 1
    fi

    if printf '%s\n' "$smtp_log" | grep -qE '^[45][0-9][0-9][ -]'; then
        log_error "SMTP relay rejected the message:"
        printf '%s\n' "$smtp_log" | grep -E '^[45][0-9][0-9][ -]' | tail -3
        exit 1
    fi

    log_info "✓ Email accepted by SMTP relay"
    echo ""
    log_info "Recent SMTP relay logs:"
    docker compose logs smtp-relay --tail 20
    echo ""
    log_info "If you don't receive the email, check:"
    log_info "  1. Spam/Junk folder"
    log_info "  2. Recipient email address: $recipient"
    log_info "  3. SMTP credentials in .env.smtp"
    log_info "  4. Relay domains (*.net, *.com, *.org, *.de)"
}

create_grafana_token() {
    local admin_user="${GRAFANA_ADMIN_USER:-admingrafana}"
    local sa_id token

    if [ -z "${GRAFANA_ADMIN_PASSWORD:-}" ]; then
        log_error "GRAFANA_ADMIN_PASSWORD fehlt in $CONFIG_FILE"
        exit 1
    fi

    if [ -n "${GRAFANA_TOKEN:-}" ]; then
        log_warn "GRAFANA_TOKEN ist bereits gesetzt – der neue Token ersetzt ihn nach dem Eintragen."
    fi

    local http_code
    http_code=$(docker compose exec -T \
        -e GU="$admin_user" -e GP="$GRAFANA_ADMIN_PASSWORD" \
        grafana sh -s <<'INNER'
curl -s -o /dev/null -w '%{http_code}' -u "$GU:$GP" http://localhost:3000/api/org
INNER
)
    if [ "$http_code" != "200" ]; then
        log_error "Grafana-Login fehlgeschlagen (HTTP $http_code). GRAFANA_ADMIN_USER/GRAFANA_ADMIN_PASSWORD in $CONFIG_FILE prüfen."
        exit 1
    fi

    sa_id=$(docker compose exec -T \
        -e GU="$admin_user" -e GP="$GRAFANA_ADMIN_PASSWORD" \
        grafana sh -s <<'INNER'
curl -s -u "$GU:$GP" "http://localhost:3000/api/serviceaccounts/search?query=selfservice" \
  | grep -o '"id":[0-9]*' | head -n1 | cut -d: -f2
INNER
)

    if [ -z "$sa_id" ]; then
        log_info "Lege Service-Account 'selfservice' an ..."
        sa_id=$(docker compose exec -T \
            -e GU="$admin_user" -e GP="$GRAFANA_ADMIN_PASSWORD" \
            grafana sh -s <<'INNER'
curl -s -u "$GU:$GP" -X POST -H "Content-Type: application/json" \
  -d '{"name":"selfservice","role":"Admin"}' \
  http://localhost:3000/api/serviceaccounts \
  | grep -o '"id":[0-9]*' | head -n1 | cut -d: -f2
INNER
)
    fi

    if [ -z "$sa_id" ]; then
        log_error "Service-Account konnte nicht ermittelt werden."
        exit 1
    fi

    token=$(docker compose exec -T \
        -e GU="$admin_user" -e GP="$GRAFANA_ADMIN_PASSWORD" \
        -e SA_ID="$sa_id" -e TOKEN_NAME="mintfv-$(date +%Y%m%d-%H%M%S)" \
        grafana sh -s <<'INNER'
curl -s -u "$GU:$GP" -X POST -H "Content-Type: application/json" \
  -d "{\"name\":\"$TOKEN_NAME\"}" \
  "http://localhost:3000/api/serviceaccounts/$SA_ID/tokens" \
  | grep -o '"key":"[^"]*"' | cut -d'"' -f4
INNER
)

    if [ -z "$token" ]; then
        log_error "Token konnte nicht erzeugt werden."
        exit 1
    fi

    echo ""
    log_info "Grafana-Service-Account-Token (wird nur einmal angezeigt):"
    echo "$token"
    echo ""
    log_warn "Trage ihn in $CONFIG_FILE ein: GRAFANA_TOKEN=<token>"
    log_info "Danach: docker compose up -d --force-recreate selfservice"
    log_info "Alte Tokens können in Grafana unter Administration -> Users and access -> Service accounts widerrufen werden."
}

show_usage() {
    cat << EOF
MintFV Management Script

Usage: $0 {command} [options]

Commands:
    init                Initialize directory structure and SSL certificates
    start               Start all services
    stop                Stop all services
    restart             Restart all services
    recreate            Recreate all services from docker-compose.yaml
    status              Show service status
    logs [service]      Show logs (optional: specific service)
    version             Show service versions from docker-compose.yaml
    test-email [addr]   Send test email via SMTP relay (optional: recipient address)
    grafana-token       Create a Grafana service-account token for the selfservice

    request-cert        Request real SSL certificate from Let's Encrypt
    force-renewal       Force renewal of existing SSL certificate
    enable-ssl          Enable HTTPS (switches nginx to SSL config)
    disable-ssl         Disable HTTPS (switches nginx to HTTP-only config)

    cleanup             Remove all containers and data (destructive!)

Examples:
    $0 init             # First-time setup
    $0 start            # Start all services
    $0 status           # Check service status
    $0 logs nginx       # Show nginx logs
    $0 test-email       # Send test email (interactive)
    $0 test-email user@example.com  # Send test email to specific address
    $0 grafana-token    # Create GRAFANA_TOKEN for the selfservice

Configuration:
    Edit .env to change domain, email, and other settings
Environment:
    MINTFV_ENV_FILE       Env-Datei statt .env verwenden (Default: .env)
    HEALTH_WAIT_TIMEOUT   Maximale Wartezeit in Sekunden (Default: 180)

EOF
}

# Main command handler
main() {
    local command="${1:-}"

    case "$command" in
        init)
            check_requirements
            load_config
            init_directories
            init_ssl
            recreate_services
            log_info ""
            log_info "=== Initialization Complete ==="
            log_info "Services are running with dummy SSL certificates"
            log_info ""
            log_info "Next steps:"
            log_info "  1. Verify nginx is accessible: http://$DOMAIN"
            log_info "  2. Request real certificate: $0 request-cert"
            log_info "  3. Enable HTTPS: $0 enable-ssl"
            ;;

        start)
            check_requirements
            load_config
            start_services
            ;;

        recreate)
            check_requirements
            load_config
            recreate_services
            ;;

        stop)
            stop_services
            ;;

        restart)
            restart_services
            ;;

        status)
            show_status
            ;;

        logs)
            show_logs "${2:-}"
            ;;

        version)
            show_version
            ;;

        test-email)
            check_requirements
            load_config
            test_email "${2:-}"
            ;;

        grafana-token)
            check_requirements
            load_config
            create_grafana_token
            ;;

        request-cert)
            check_requirements
            load_config
            request_real_certificate
            ;;

        force-renewal)
            check_requirements
            load_config
            request_real_certificate_force
            ;;

        enable-ssl)
            check_requirements
            load_config
            enable_ssl
            restart_services
            ;;

        disable-ssl)
            disable_ssl
            restart_services
            ;;

        cleanup)
            cleanup
            ;;

        *)
            show_usage
            exit 1
            ;;
    esac
}

main "$@"
