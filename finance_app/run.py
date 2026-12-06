import os
from app import create_app
from app.extensions import socketio

app = create_app()

if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() in ("true", "1", "t")
    host = os.getenv("FLASK_HOST", "127.0.0.1")
    socketio.run(
        app, debug=debug_mode, host=host, port=5000, allow_unsafe_werkzeug=True
    )
