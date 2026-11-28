from pathlib import Path
import os
import secrets

from flask import Flask, jsonify, send_from_directory, request, session
from dotenv import load_dotenv

from .config import Config
from .routes import API_BLUEPRINTS


def create_app():
    backend_folder = Path(__file__).resolve().parent
    load_dotenv(backend_folder / ".env")

    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY") or app.config.get("SECRET_KEY")

    frontend_folder = Path(__file__).resolve().parent.parent / "frontend"
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["SESSION_COOKIE_SECURE"] = False

    @app.before_request
    def protect_session_mutations():
        if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
            return None
        if request.path == "/api/auth/login":
            return None
        if "role" not in session:
            return None

        supplied_token = request.headers.get("X-CSRF-Token", "")
        session_token = session.get("csrf_token", "")
        if not session_token or not supplied_token or not secrets.compare_digest(supplied_token, session_token):
            return jsonify(error="Invalid or missing CSRF token"), 403
        return None

    @app.get("/")
    def frontend():
        return send_from_directory(frontend_folder, "index.html")

    @app.get("/style.css")
    def frontend_styles():
        return send_from_directory(frontend_folder, "style.css")

    @app.get("/app.js")
    def frontend_script():
        return send_from_directory(frontend_folder, "app.js")

    for blueprint in API_BLUEPRINTS:
        app.register_blueprint(blueprint, url_prefix=f"/api/{blueprint.name}")

    @app.get("/api/health")
    def health_check():
        return jsonify(status="ok", service="gym-management-api")

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify(error="Not found"), 404

    @app.errorhandler(500)
    def internal_server_error(_error):
        app.logger.exception("Unhandled server error")
        return jsonify(error="Internal server error"), 500

    return app


if __name__ == "__main__":
    create_app().run()
