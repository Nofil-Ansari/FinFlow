import os
from flask import Flask
from .config import config_map
from .extensions import db, migrate, login_manager, csrf, mail, oauth, socketio, limiter


def create_app(config_name=None):
    """Application factory."""
    if config_name is None:
        config_name = os.getenv("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_map[config_name])

    # Enforce strict SECRET_KEY validation in production
    if config_name == "production":
        secret = os.environ.get("SECRET_KEY")
        if not secret or secret in (
            "dev-secret-key-change-me",
            "dev-secret-change-me-in-production",
        ):
            raise ValueError(
                "SECRET_KEY environment variable must be set to a secure, unique value in production."
            )
        app.config["SECRET_KEY"] = secret

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)
    mail.init_app(app)
    oauth.init_app(app)
    socketio.init_app(app)
    limiter.init_app(app)

    # Register Google OAuth when valid credentials are present
    client_id = (app.config.get("GOOGLE_CLIENT_ID") or "").strip()
    client_secret = (app.config.get("GOOGLE_CLIENT_SECRET") or "").strip()
    oauth_configured = bool(
        client_id
        and client_secret
        and not client_id.startswith("your-")
        and not client_secret.startswith("your-")
    )
    app.config["GOOGLE_OAUTH_ENABLED"] = oauth_configured
    if oauth_configured:
        oauth.register(
            name="google",
            client_id=client_id,
            client_secret=client_secret,
            server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
            client_kwargs={"scope": "openid email profile"},
        )

    # Ensure upload directory exists
    os.makedirs(app.config.get("UPLOAD_FOLDER", "uploads"), exist_ok=True)

    # Register blueprints
    _register_blueprints(app)

    # Register user loader
    _register_user_loader()

    # Configure Flask-Login
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "info"

    # Register template context processors
    _register_context_processors(app)

    # Register WebSocket namespaces
    _register_websocket_namespaces()

    # Root route redirect
    @app.route("/")
    def index():
        from flask_login import current_user
        from flask import redirect, url_for

        if current_user.is_authenticated:
            return redirect(url_for("dashboard.index"))
        return redirect(url_for("auth.login"))

    # Direct auth route aliases
    @app.route("/login")
    def login_redirect():
        from flask import redirect, url_for

        return redirect(url_for("auth.login"))

    @app.route("/register")
    def register_redirect():
        from flask import redirect, url_for

        return redirect(url_for("auth.register"))

    @app.route("/logout")
    def logout_redirect():
        from flask import redirect, url_for

        return redirect(url_for("auth.logout"))

    return app


def _register_blueprints(app):
    """Register all Flask blueprints."""
    from .auth import auth_bp
    from .dashboard import dashboard_bp
    from .transactions import transactions_bp
    from .accounts import accounts_bp
    from .budgets import budgets_bp
    from .savings import savings_bp
    from .investments import investments_bp
    from .recurring import recurring_bp
    from .tags import tags_bp
    from .imports import imports_bp
    from .reports import reports_bp
    from .api import api_bp
    from .ai import ai_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(transactions_bp)
    app.register_blueprint(accounts_bp)
    app.register_blueprint(budgets_bp)
    app.register_blueprint(savings_bp)
    app.register_blueprint(investments_bp)
    app.register_blueprint(recurring_bp)
    app.register_blueprint(tags_bp)
    app.register_blueprint(imports_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(api_bp, url_prefix="/api/v1")
    app.register_blueprint(ai_bp)


def _register_user_loader():
    """Set up Flask-Login user loader."""
    from .models.user import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))


def _register_websocket_namespaces():
    """Register WebSocket namespaces for real-time streaming."""
    from .services.ledger_stream import DefaultNamespace, LedgerNamespace

    socketio.on_namespace(DefaultNamespace("/"))
    socketio.on_namespace(LedgerNamespace("/ws/ledger"))


def _register_context_processors(app):
    """Global template context variables."""

    @app.context_processor
    def inject_globals():
        return {
            "app_name": "FinanceFlow",
            "config": app.config,
            "google_oauth_enabled": bool(app.config.get("GOOGLE_OAUTH_ENABLED")),
        }
