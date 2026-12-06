import os
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from flask_mail import Mail
from authlib.integrations.flask_client import OAuth
from flask_socketio import SocketIO
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
csrf = CSRFProtect()
mail = Mail()
oauth = OAuth()


def get_cors_allowed_origins():
    """Return allowed Socket.IO CORS origins, disallowing wildcard '*' and dev defaults in production."""
    cors_env = os.getenv("CORS_ALLOWED_ORIGINS")
    if cors_env:
        return [
            o.strip() for o in cors_env.split(",") if o.strip() and o.strip() != "*"
        ]
    if os.getenv("FLASK_ENV", "development").lower() == "production":
        return []
    return [
        "http://localhost:5000",
        "http://127.0.0.1:5000",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]


# Configurable CORS for SocketIO (disallows wildcard '*' to prevent cross-site hijacking)
cors_origins = get_cors_allowed_origins()

socketio = SocketIO(cors_allowed_origins=cors_origins, async_mode="threading")

# Rate limiting extension for auth & sensitive endpoints
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[],
    storage_uri="memory://",
)

login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access this page."
login_manager.login_message_category = "info"
