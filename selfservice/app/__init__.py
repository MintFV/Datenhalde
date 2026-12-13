from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from .config import Config
from .extensions import csrf, db, limiter, login_manager, mail, migrate


def create_app() -> Flask:
    app = Flask(__name__, static_url_path="/selfservice/static")
    app.config.from_object(Config)
    # nginx läuft als einziger Reverse Proxy davor und setzt X-Forwarded-For
    # (rechteste Adresse = Client). Nur ein Hop wird vertraut.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)  # type: ignore[method-assign]

    # Initialisiere Extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    mail.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Bitte melde dich an, um auf diese Seite zuzugreifen."
    login_manager.login_message_category = "warning"

    from .models import User

    @login_manager.user_loader
    def load_user(user_id: str) -> User | None:
        try:
            parsed_user_id = int(user_id)
        except (TypeError, ValueError):
            return None

        return db.session.get(User, parsed_user_id)

    # Blueprints registrieren
    from .auth import bp as auth_bp

    app.register_blueprint(auth_bp, url_prefix="/selfservice")

    from .dashboard import bp as dashboard_bp

    app.register_blueprint(dashboard_bp, url_prefix="/selfservice")

    from .mqtt import bp as mqtt_bp

    app.register_blueprint(mqtt_bp, url_prefix="/selfservice/mqtt")

    from .tenant import bp as tenant_bp

    app.register_blueprint(tenant_bp, url_prefix="/selfservice")

    from .grafana import bp as grafana_bp

    app.register_blueprint(grafana_bp, url_prefix="/selfservice")

    @app.cli.command("seed-platform-admin")
    def seed_platform_admin_command() -> None:
        from .platform_admin import seed_platform_admin

        seed_platform_admin(app.config["PLATFORM_ADMIN_EMAIL"])

    @app.cli.command("grafana-sync")
    def grafana_sync_command() -> None:
        from .grafana import service as grafana_service
        from .models import Tenant

        if not grafana_service.is_configured():
            print("Grafana ist nicht konfiguriert (GRAFANA_TOKEN fehlt).")
            return
        grafana_service.sync_system()
        for tenant in Tenant.query.filter_by(status="active").all():
            grafana_service.sync_tenant(tenant)
            print(f"Synchronisiert: {tenant.tenant_id}")

    # Health-Endpunkt (für Docker-Healthcheck + nginx)
    @app.route("/selfservice/health")
    def health():
        return {"status": "ok"}, 200

    return app
